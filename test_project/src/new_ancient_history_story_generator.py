import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
import time
from datetime import datetime

import google.generativeai as genai

from src.config import (
    FILE_PATTERNS,
    BEDTIME_SETTINGS
)
from src.base import BaseComponent
from src.utils import retry_with_backoff, rate_limiter

# Use the same API key as topic_generator
API_KEY =  "AIzaSyBlLw90kILHO3eFHI4mG-cnQWEui-S9CTE"

logger = logging.getLogger(__name__)

class NewAncientHistoryStoryGenerator(BaseComponent):
    """Generates terrifying horror stories for a horror-themed YouTube channel."""

    def __init__(self, output_dir: Optional[Path] = None):
        super().__init__(output_dir)
        self._setup_api()

    def _setup_api(self) -> None:
        """Setup Gemini API with the same key as topic generator"""
        try:
            # Configure API key
            genai.configure(api_key=API_KEY)
            
            # Initialize model with same configuration style as topic_generator
            self.outline_model = genai.GenerativeModel(
                'gemini-2.5-flash', # Keeping 2.5-flash as requested
                generation_config={
                    "response_mime_type": "application/json",
                    "response_schema": {
                        "type": "OBJECT",
                        "properties": {
                            "story_title": {"type": "STRING"},
                            "video_title": {"type": "STRING"},
                            "video_description": {"type": "STRING"},

                            "total_chapters": {"type": "INTEGER"},
                            "chapter_outlines": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "chapter_number": {"type": "INTEGER"},
                                        "chapter_title": {"type": "STRING"},
                                        "key_events": {"type": "ARRAY", "items": {"type": "STRING"}}
                                    }
                                }
                            }
                        }
                    }
                }
            )

            # For chapter generation, use gemini-pro instead of flash for better quality
            self.chapter_model = genai.GenerativeModel(
                'gemini-2.5-flash',
                generation_config={
                    "temperature": 0.7,
                    "response_mime_type": "application/json",
                    "response_schema": {
                        "type": "OBJECT",
                        "properties": {
                            "scenes": {
                                "type": "ARRAY",
                                "items": {
                                    "type": "OBJECT",
                                    "properties": {
                                        "scene_number": {"type": "INTEGER"},
                                        "narration_text": {"type": "STRING"},
                                        "image_prompt": {"type": "STRING"}
                                    },
                                    "required": ["scene_number", "narration_text", "image_prompt"]
                                }
                            }
                        },
                        "required": ["scenes"]
                    }
                }
            )
            
            logger.info("Successfully initialized Gemini API models")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini API: {str(e)}")
            raise RuntimeError("Failed to initialize Gemini API")

    def _create_outline_prompt(self, user_prompt: str) -> str:
        """Create prompt for master outline generation

        Args:
            user_prompt: The core horror concept

        Returns:
            Prompt string
        """
        total_chapters = BEDTIME_SETTINGS["target_word_count"] // 1000
        scenes_per_chapter = BEDTIME_SETTINGS["scenes_per_chapter"]

        # Define the JSON schema example explicitly to guide the model for HORROR
        JSON_SCHEMA_EXAMPLE = f"""
{{
  "story_title": "One short story title that hints at the main theme of the story",
  "video_title": "[Terrifying Hook like They burried everyone except her] | Horror Story",
  "video_description": "A chilling YouTube video description written in a suspenseful, unnerving tone.",
  "total_chapters": {total_chapters},
  "chapter_outlines": [
    {{
      "chapter_number": 1,
      "chapter_title": "Chapter title that hints at the first sign of wrongness or a disturbing discovery",
      "key_events": [
        "The protagonist arrives at a new, unsettling location",
        "An inexplicable event occurs, dismissed as mundane"
      ],
    }}
    // ... repeat for remaining chapters, ensuring exactly {total_chapters} chapters
  ]
}}
"""

        return f"""
        You are a master of modern horror, an author with 25 years of experience crafting tales of psychological dread, supernatural terror, and existential fear. You specialize in stories that are deeply unsettling and build suspense slowly, designed to keep the listener on the edge of their seat, anticipating the next scare.

        Create a detailed outline for a {total_chapters}-chapter horror story about: **{user_prompt}**.

        The story must:
        - Use simple language and simple vocabulary.
        - Be grounded in a relatable reality that slowly unravels, making the horror more impactful.
        - Be told in a **dark, suspenseful, and unnerving** tone — never campy or comical, always taking the horror seriously.
        - Build dread through **psychological tension, atmosphere, and a sense of the uncanny** rather than relying solely on jump scares.
        - Use **direct, chilling narration** that occasionally breaks the fourth wall to address the listener's own fears. For example:
        - “But you’ve felt that too, haven’t you? The feeling of being watched.”

        Each chapter will be exactly 1000 words and contain {scenes_per_chapter} scenes.

        OUTLINE GENERATION GUIDELINES:
        - Use 1–2 central characters whose sanity and safety are systematically dismantled by the story's events.
        - Each chapter must escalate the threat — a strange event becomes a pattern, a suspicion becomes a terrifying certainty.
        - Progress the story like a descent into madness: through strange sounds, unsettling discoveries, psychological manipulation, and the erosion of trust.
        - End each chapter with a disturbing revelation or a terrifying cliffhanger that leaves the listener breathless.

        Tone, Style, and Storytelling Notes:
        - Narrate with a grave, serious voice — as if recounting a terrible, true event.
        - Directly engage the listener's fears, making them feel implicated in the story.
        - When emotion arises, focus on raw, primal fear — panic, dread, paranoia, desperation in simple language.
        - Let the horror build relentlessly, tightening its grip with each chapter until the final, terrifying conclusion.

        **CRUCIAL INSTRUCTION FOR JSON OUTPUT:**
        You MUST respond with ONLY the JSON object, and absolutely no other text, explanation, or markdown formatting (e.g., no ```json or ```). The response should be a pure JSON string.
        **There should only be one Video Title and one Video Description.**
        **RETURNED JSON STRUCTURE EXAMPLE:**
        {JSON_SCHEMA_EXAMPLE}
        """

    @retry_with_backoff(max_retries=3, base_delay=2.0)
    @rate_limiter(calls=1, period=6.0)
    def _generate_outline(self, prompt: str) -> Dict[str, Any]:
        """Generate the master outline with retry logic"""
        try:
            logger.info("Generating horror story outline...")

            response = self.outline_model.generate_content(prompt)
            # Add this for debugging the raw response if issues persist
            logger.info(f"Raw response from outline_model:\n{response.text}")
            return self._clean_and_parse_json(response.text)

        except Exception as e:
            logger.error(f"Failed to generate outline: {str(e)}")
            raise

    def _create_chapter_prompt(self, chapter_num: int,
                           chapter_outline: Dict[str, Any],
                           previous_chapters: List[Dict[str, Any]],
                           original_story_prompt: str) -> str:
        """Create prompt for chapter generation

        Args:
            chapter_num: Chapter number
            chapter_outline: Outline for this chapter
            previous_chapters: List of previously generated chapters
            original_story_prompt: The initial high-level story topic/prompt (e.g., "Haunted Asylum")

        Returns:
            Prompt string
        """
        # Build context from previous chapters
        context = ""
        if previous_chapters:
            context += "Previous chapters summary:\n"
            for prev_chapter in previous_chapters:
                context += f"\nChapter {prev_chapter['chapter_number']}: {prev_chapter['chapter_title']}\n"
                context += "-" * 50 + "\n"  # Add separator for readability
                
                # Add ALL scenes from this chapter
                if prev_chapter['scenes']:
                    for scene in prev_chapter['scenes']:
                        context += f"\nScene {scene['scene_number']}:\n"
                        context += f"{scene['narration_text']}\n"
                        context += "-" * 30 + "\n"  # Add scene separator
                
                context += "=" * 50 + "\n"  # Add chapter separator
        else:
            context = "This is the beginning of the story. No previous context available."

        # Determine if this is the first or last chapter
        is_first_chapter = chapter_num == 1
        is_last_chapter = chapter_num == chapter_outline.get("total_chapters", BEDTIME_SETTINGS.get("default_chapters", 8))
        
        # Special instructions based on chapter position
        chapter_position_instructions = ""
        if is_first_chapter:
            chapter_position_instructions = """
            This is the FIRST chapter of the story. Start with a direct, unsettling address to the audience, like "Come closer," or "You've been feeling it too, haven't you?" to immediately set a creepy, intimate tone.
            Introduce the core terrifying concept of the story in a way that hooks the listener instantly.
            Encourage the audience to like and subscribe, framing it as a way to 'join us in the shadows' or 'never miss a nightmare' before diving into the main narrative.
            The opening scene must establish a character and a situation that feels normal at first, but with a subtle hint of wrongness lurking just beneath the surface.
            """
        elif is_last_chapter:
            chapter_position_instructions = """
            This is the LAST chapter of the story. It must build to a **terrifying and unforgettable climax**. There should be no sense of relief.
            The ending must provide a twisted form of 'closure'—either by revealing the full, horrifying truth or by leaving the protagonist (and the listener) in a state of perpetual dread.
            End with a chilling final line that lingers long after the story is over. Something that makes the listener question their own safety.
            """
        else:
            chapter_position_instructions = """
            This is a MIDDLE chapter of the story. It must escalate the horror established in previous chapters. Deepen the mystery and increase the stakes for the protagonist.
            Begin this chapter by immediately building on the previous chapter's cliffhanger or unsettling revelation.
            End the chapter with a new, more intense scare or a disturbing twist that propels the narrative forward into greater danger.
            """

        scenes_per_chapter = BEDTIME_SETTINGS["scenes_per_chapter"]
        
        # Create a more explicit JSON example for HORROR
        json_example = f"""
{{
  "scenes": [
    {{
      "scene_number": 1,
      "narration_text": "The only sound in the old house was the rhythmic drip of a leaky faucet, a steady beat in the oppressive silence. It was the third night since Mark had moved in, and the third night he'd woken up at exactly 3:07 AM. He told himself it was just the stress of the move, the unfamiliarity of the place. But then he heard it—a soft, dry scratching from inside his closet door. It was slow, deliberate. Like a fingernail dragging across old wood. He held his breath, listening. Silence returned, deeper and more menacing than before. He knew he was alone in the house. He had to be. But the image of that closet door, slightly ajar in the moonlight, filled him with a primal, icy dread.",
      "image_prompt": "A man sitting up in bed in a dark bedroom and shown from the back. Moonlight streams from a window, illuminating a sliver of the deep darkness within the closet. Do not show character face at all."
    }},
    {{
      "scene_number": 2,
      "narration_text": "He finally found the courage to get out of bed, his feet cold on the bare floorboards. Each step was a thunderclap in the quiet room. He reached for the closet door, his hand trembling. The scratching started again, this time faster, more frantic. It wasn't just a sound now; he could feel the vibrations through the cheap hollow-core door. It was desperate. Something wanted out. Or perhaps... something wanted in. He snatched his hand back, a strangled gasp escaping his lips. In the gap between the door and the frame, he thought he saw a flicker of movement. Not a shadow, but something solid. Something pale.",
      "image_prompt": "A distant image of a man's terrified face, wearing face mask to hide his mouth, illuminated by the faint glow of his phone screen, as his hand hovers inches from a closet doorknob. The focus is on his wide, fearful eyes."
    }}
    // ... more scenes, exactly {scenes_per_chapter} total
  ]
}}
"""

        return f"""
            You are a master horror storyteller, narrating a terrifying story for a popular horror YouTube channel. Your voice is grave and serious, drawing the listener into a world of fear and suspense.

            You are now writing Chapter {chapter_num} of a horror story.

        The **overall story topic** is: "{original_story_prompt}". This is the core concept of the horror you are building.

        Chapter Outline (for your reference):
        {json.dumps(chapter_outline, indent=2)}

        {chapter_position_instructions}

            **The story must:**
            - Use simple language and simple vocabulary.
            - Be **deeply unsettling**, focusing on psychological dread, atmosphere, and suspense.
            - Be told in a dark, serious, and compelling tone — the horror is real and inescapable.
            - Directly engage the listener's fears through chilling questions or unnerving asides. For example:
            - “We all know that sound, don’t we? The one that doesn't belong.”
            - “What would you do if you saw your own face looking back at you from a stranger's window?”
            - Avoid clichés and cheap jump scares. The fear should come from the narrative itself.
            - Focus on the protagonist's deteriorating mental state and perception of reality.
            - Reveal the horror in layers, with each discovery being more disturbing than the last.
            - Build a relentless sense of dread that culminates in a truly terrifying climax.

            TONE AND STYLE GUIDELINES:

            1. GRAVE & SUSPENSEFUL NARRATION
            Speak with a slow, deliberate pace that builds tension. Your tone is serious. Let the weight of the story be felt in every word. But use simple language and simple vocabulary.

            2. CHARACTER-DRIVEN FEAR
            Focus on the protagonist's internal experience of terror. Show their fear, their paranoia, their desperate attempts to rationalize the irrational. The listener experiences the horror through the character's eyes.

            3. ATMOSPHERIC DREAD
            Describe the environment in a way that makes it feel threatening. Use details like the quality of silence, the way shadows move, the feeling of being watched, to create a constant sense of unease, but use simple language and simple vocabulary.

            4. RELENTLESS PACING
            Each scene should tighten the screws. Start with an unsettling premise, introduce a complication or a new terror, and end on a note of heightened fear or a disturbing revelation. The tension should never let up. But use simple language and simple vocabulary.

            **SCENE INSTRUCTIONS:**

            - Create exactly **{scenes_per_chapter} scenes** totaling 1000 words.
            - Each scene must include:
            - `"narration_text"`: The story told in a chilling, suspenseful voice.
            - `"image_prompt"`: A **photorealistic and cinematic visual** that captures a key, unsettling moment but it should not show a close up of a face. the facial features should be completely hidden. the character should not face directly to the camera. The character MUST wear a face mask to hide his or her mouth with only eyes visible.

            **Narration Guidelines:**
            - Use clear, direct language. The horror should be in the events, not in flowery prose.
            - Keep the narration grounded and immediate.
            - Use simple language and simple vocabulary.
            - Engage the listener with direct questions that tap into common fears.
            - Maintain continuity with the previous chapter, escalating the threat.
            - End with a chilling cliffhanger or a disturbing image that will stick with the listener.
            - DO NOT INCLUDE "*" in the narration text.

            **Image Prompt Guidelines:**
            - Describe a **specific, concrete visual moment** from the narration.
            - The scene should be described as **photorealistic, cinematic, and unsettling**.
            - Focus on lighting, shadow, character expression, and unnerving details.
            - Do **not** mention camera angles, specific lenses, or film stocks.
            - Example:
            - "A young woman stands frozen in a dimly lit hallway, staring at a family portrait on the wall"

        Previous Story Context:
        {context}

        YOU MUST return a JSON object with EXACTLY this structure:
        {json_example}

            Ensure each scene's narration methodically builds the terror, while the image_prompt provides a visually arresting and frightening snapshot of the horror as it unfolds.
            """


    @retry_with_backoff(max_retries=3, base_delay=2.0)
    @rate_limiter(calls=1, period=6.0)
    def _generate_chapter(self, prompt: str) -> Dict[str, Any]:
        """Generate a single chapter with retry logic"""
        try:
            logger.info("Generating chapter content...")

            response = self.chapter_model.generate_content(prompt)
            return self._clean_and_parse_json(response.text)

        except Exception as e:
            logger.error(f"Failed to generate chapter: {str(e)}")
            raise

    
    


    def _calculate_story_stats(self, story_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate statistics about the generated story

        Args:
            story_data: Parsed story JSON data

        Returns:
            Dictionary with story statistics
        """
        total_words = 0
        scene_word_counts = []

        # Calculate from flattened scenes list
        for scene in story_data.get('scenes', []):
            word_count = len(scene['narration_text'].split())
            scene_word_counts.append(word_count)
            total_words += word_count

        return {
            "total_words": total_words,
            "scene_count": len(story_data.get('scenes', [])),
            "chapter_count": len(story_data.get('chapters', [])),
            "scene_word_counts": scene_word_counts,
            "avg_words_per_scene": total_words / len(scene_word_counts) if scene_word_counts else 0,
            "target_total_words": BEDTIME_SETTINGS["target_word_count"],
            "word_count_ratio": total_words / BEDTIME_SETTINGS["target_word_count"] if BEDTIME_SETTINGS["target_word_count"] else 0
        }

    def process(self, user_prompt: str, **kwargs) -> Dict[str, Any]:
        """Process a user prompt to generate a complete horror story

        Args:
            user_prompt: User's horror story concept

        Returns:
            Dict with story data and metadata
        """
        logger.info(f"Generating horror story for: {user_prompt}")

        try:
            # Stage 1: Generate master outline
            outline_prompt = self._create_outline_prompt(user_prompt)
            outline = self._generate_outline(outline_prompt)

            # Save outline to file
            timestamp = self.get_timestamp()
            outline_file = self.output_dir / f"story_outline_{timestamp}.json"
            with open(outline_file, "w", encoding="utf-8") as f:
                json.dump(outline, f, indent=2, ensure_ascii=False)

            logger.info(f"Story outline saved to: {outline_file}")

            # Stage 2: Initialize story data with metadata
            story_data = {
                "video_title": outline["video_title"],
                "video_description": outline["video_description"],
                "target_total_words": BEDTIME_SETTINGS["target_word_count"],
                "total_chapters": outline["total_chapters"],
                "chapters": [],
                "scenes": []
            }

            # Stage 3: Generate chapters sequentially
            global_scene_counter = 1
            for chapter_num in range(1, outline["total_chapters"] + 1):
                # Ensure chapter_num exists in outline (robustness)
                if chapter_num - 1 >= len(outline["chapter_outlines"]):
                    logger.error(f"Outline specifies {outline['total_chapters']} chapters but only {len(outline['chapter_outlines'])} outlines are provided. Stopping generation.")
                    break # Exit loop if outline is malformed

                chapter_outline = outline["chapter_outlines"][chapter_num - 1]
                chapter_outline["total_chapters"] = outline["total_chapters"]

                logger.info(f"Generating Chapter {chapter_num}: {chapter_outline['chapter_title']}")

                # Generate chapter with context from previous chapters and the original user prompt
                chapter_prompt = self._create_chapter_prompt(
                    chapter_num,
                    chapter_outline,
                    story_data["chapters"],
                    user_prompt # Pass the original user prompt here
                )

                chapter_data = self._generate_chapter(chapter_prompt)

                # Format chapter data
                chapter = {
                    "chapter_number": chapter_num,
                    "chapter_title": chapter_outline["chapter_title"],
                    "scenes": []
                }

                # Process scenes
                if "scenes" not in chapter_data:
                    logger.error(f"Chapter {chapter_num} response missing 'scenes' array. Skipping chapter.")
                    continue

                for i, scene in enumerate(chapter_data["scenes"], 1):
                    scene_data = {
                        "scene_number": i,
                        "narration_text": scene.get("narration_text", ""),
                        "image_prompt": scene.get("image_prompt", ""),
                        "chapter_number": chapter_num
                    }
                    chapter["scenes"].append(scene_data)

                    # Add to flattened scenes array with global numbering
                    flattened_scene = scene_data.copy()
                    flattened_scene["scene_number"] = global_scene_counter
                    story_data["scenes"].append(flattened_scene)
                    global_scene_counter += 1

                story_data["chapters"].append(chapter)

                # Save progress after each chapter
                story_file = self.output_dir / FILE_PATTERNS["story"].format(timestamp=timestamp)
                with open(story_file, "w", encoding="utf-8") as f:
                    json.dump(story_data, f, indent=2, ensure_ascii=False)

                logger.info(f"Chapter {chapter_num} generated and saved")

            # Calculate statistics
            stats = self._calculate_story_stats(story_data)

            # Final save
            story_file = self.output_dir / FILE_PATTERNS["story"].format(timestamp=timestamp)
            with open(story_file, "w", encoding="utf-8") as f:
                json.dump(story_data, f, indent=2, ensure_ascii=False)

            logger.info(f"Horror story saved to: {story_file}")

            return {
                "story_data": story_data,
                "story_file": str(story_file),
                "outline_file": str(outline_file),
                "metadata": {
                    "statistics": stats,
                    "timestamp": timestamp,
                    "outline": outline
                }
            }

        except Exception as e:
            logger.error(f"Failed to generate horror story: {e}")
            raise

    def test(self) -> bool:
        """Test the horror story generator

        Returns:
            True if test passes, False otherwise
        """
        logger.info("[HorrorStoryGenerator] Running tests...")

        try:
            # Test with a simple prompt
            test_prompt = "A haunted lighthouse"
            # Ensure output directory exists for tests
            if self.output_dir:
                self.output_dir.mkdir(parents=True, exist_ok=True)
            result = self.process(test_prompt)

            if result and "story_data" in result and "metadata" in result:
                stats = result["metadata"]["statistics"]
                logger.info(f"Test successful! Generated story with {stats['scene_count']} scenes")
                logger.info(f"Total words: {stats['total_words']}, Target: {stats['target_total_words']}")
                logger.info(f"Story file: {result['story_file']}")
                logger.info(f"Outline file: {result['outline_file']}")

                # Add some basic assertions for robustness
                assert stats['total_words'] > 0, "Generated story has no words."
                assert stats['scene_count'] > 0, "Generated story has no scenes."
                assert stats['chapter_count'] == result['story_data']['total_chapters'], "Chapter count mismatch."

                return True
            else:
                logger.error("Test failed: Incomplete result")
                return False

        except Exception as e:
            logger.error(f"Test failed with error: {str(e)}")
            return False

    def _clean_and_parse_json(self, raw_response: str) -> Dict[str, Any]:
        """Clean and parse JSON response from Gemini, with resilience for markdown blocks and malformed responses."""
        import re

        logger.debug("Attempting to clean and parse Gemini response...")

        # 1. Remove markdown-style code block if it exists
        cleaned_response = raw_response.strip()

        if cleaned_response.startswith("```"):
            # Use re.DOTALL to match across newlines for multi-line markdown blocks.
            # This regex pattern robustly removes both leading "```json" (or just "```") and trailing "```" fences.
            cleaned_response = re.sub(r"^\s*```(?:json)?\s*|\s*```\s*$", "", cleaned_response, flags=re.DOTALL).strip()

        # Log cleaned response for debugging (trimmed to avoid long dumps)
        logger.debug(f"Cleaned response (first 500 chars): {cleaned_response[:500]}")

        # 2. Try direct parse
        try:
            data = json.loads(cleaned_response)
            logger.debug("Successfully parsed cleaned JSON directly.")
        except json.JSONDecodeError:
            logger.warning("Direct JSON parse failed. Attempting to extract JSON object from response.")

            # 3. Fallback: Extract the first valid-looking JSON object
            json_start = cleaned_response.find('{')
            json_end = cleaned_response.rfind('}') + 1

            if json_start == -1 or json_end <= json_start:
                logger.error("No valid JSON object found in response.")
                raise ValueError("No JSON object found in response")

            json_str = cleaned_response[json_start:json_end]
            try:
                data = json.loads(json_str)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse extracted JSON: {e}")
                raise RuntimeError("Failed to parse JSON after cleanup.")

        # 4. Post-parse validation
        try:
            # Validation for outline response
            if "story_title" in data and "chapter_outlines" in data:
                required_keys = [
                    "story_title", "video_title", "video_description",
                    "total_chapters", "chapter_outlines"
                ]
                for key in required_keys:
                    if key not in data:
                        logger.warning(f"Missing key in outline: {key}")
                data.setdefault("total_chapters", BEDTIME_SETTINGS.get("default_chapters", 8))

            # Validation for chapter response
            elif "scenes" in data:
                if not isinstance(data["scenes"], list):
                    raise ValueError("'scenes' must be a list")

                for i, scene in enumerate(data["scenes"]):
                    if not isinstance(scene, dict):
                        raise ValueError(f"Scene {i+1} is not a dictionary")

                    scene.setdefault("scene_number", i + 1)

                    # Ensure narration_text and image_prompt exist, with fallback for 'text'
                    if "narration_text" not in scene:
                        if "text" in scene:
                            scene["narration_text"] = scene.pop("text")
                        else:
                            logger.warning(f"Scene {i+1} missing 'narration_text' or 'text' field. Setting to empty string.")
                            scene["narration_text"] = "" 

                    if "image_prompt" not in scene:
                        logger.warning(f"Scene {i+1} missing 'image_prompt' field. Setting to empty string.")
                        scene["image_prompt"] = ""

            else:
                logger.warning("Parsed JSON does not match expected outline or chapter structure.")

        except Exception as e:
            logger.error(f"Post-parse validation failed: {e}")
            # Re-raise to indicate a structural issue with the LLM's output
            raise ValueError(f"Invalid JSON structure after parsing: {e}")

        return data