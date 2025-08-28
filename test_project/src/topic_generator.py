import json
import google.generativeai as genai
import os
from pathlib import Path
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class TopicGenerator:
    """Generates historical mystery topics"""
    
    def __init__(self, covered_prompts_path: Optional[Path] = None):
        """Initialize the topic generator
        
        Args:
            covered_prompts_path: Path to the JSON file storing covered prompts
        """
        self.api_key = "AIzaSyCc69lZ8nKvjDrrfPaT0YTUKpWvBnJ0JEI"
        genai.configure(api_key=self.api_key)
        self.covered_prompts_path = covered_prompts_path or Path("test_project/src/covered_prompts.json")
        
        # Ensure the directory for covered_prompts_path exists
        self.covered_prompts_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.system_prompt = """You are an expert prompt engineer and master of horror fiction, specializing in **terrifying, suspenseful, and psychologically disturbing stories**. Your task is to generate a highly original and chilling User Story Prompt in a predefined format, for a YouTube channel focused on **horror stories involving haunted places, supernatural threats, cursed people or objects, and deeply unsettling psychological scenarios**.

PREVIOUSLY COVERED TOPICS AND PROMPTS:
{used_topics_and_prompts}

IMPORTANT: Generate a completely unique horror concept that hasn't been covered before.

Your response must be a JSON object with two keys: "topic_name" and "full_prompt_text".

The value for "topic_name" must be lowercase (e.g., 'mirror man', 'the hollow scream', 'the basement whispers').

The value for "full_prompt_text" must follow this EXACT template:
<Core Horror Premise>, centering on the experiences of *<Protagonist's Role/Identity>*, highlighting their <Protagonist's Fear/Conflict/Need>, and the <Key Threat or Unexplainable Horror> they must face. Explore themes of <Relevant Horror Themes, tailored to the story's nature, e.g., isolation, madness, possession, betrayal, cursed legacy, forgotten rituals, demonic presence, eerie transformations, childhood trauma, urban legend, or inescapable dread>.

Requirements for "full_prompt_text":
1. Must be fictional but feel believable within a horror setting.
2. Must be completely different from previously covered topics.
3. Must include:
    - A disturbing, eerie, or supernatural central premise in the topic_name.
    - A clearly described horror element or threat.
    - A central human protagonist with a defined role (e.g., grieving widow, teen trespasser, sleep-deprived doctor).
    - The protagonist's personal fear, conflict, or goal.
    - The nature of the horror or evil they encounter.
    - Specific horror-related themes that deepen the creepiness and emotional pull."""

    
    def _load_previously_covered_prompts(self) -> str:
        """Load previously covered topics and prompts from JSON file"""
        if not self.covered_prompts_path.exists():
            logger.warning(f"JSON file '{self.covered_prompts_path}' not found. Starting with no previously covered topics.")
            return ""

        try:
            with open(self.covered_prompts_path, 'r', encoding='utf-8') as f:
                covered_data = json.load(f)

            formatted_prompts = []
            for topic, prompt_text in covered_data.items():
                formatted_prompts.append(f"- {topic}: {prompt_text}")
            return "\n".join(formatted_prompts)

        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON from '{self.covered_prompts_path}': {e}")
            return ""
        except Exception as e:
            logger.error(f"An unexpected error occurred while loading '{self.covered_prompts_path}': {e}")
            return ""
    
    def generate_mystery_prompt(self) -> dict:
        """Generate a unique mystery prompt using the Gemini API
        
        Returns:
            dict: Contains success status, topic name, prompt text, and any error message
        """
        try:
            # Load previously covered prompts
            previous_prompts_str = self._load_previously_covered_prompts()
            
            # Format system prompt
            formatted_system_prompt = self.system_prompt.format(used_topics_and_prompts=previous_prompts_str)
            
            # Create Gemini model
            model = genai.GenerativeModel(
                'gemini-2.5-flash',
                generation_config={
                    "response_mime_type": "application/json",
                    "response_schema": {
                        "type": "OBJECT",
                        "properties": {
                            "topic_name": {"type": "STRING"},
                            "full_prompt_text": {"type": "STRING"}
                        },
                        "required": ["topic_name", "full_prompt_text"]
                    }
                }
            )
            
            # Generate content
            response = model.generate_content(formatted_system_prompt)
            parsed_json = json.loads(response.text)
            
            # Save to covered_prompts.json
            self._save_prompt(parsed_json)
            
            return {
                "success": True,
                "topic": parsed_json["topic_name"],
                "prompt": parsed_json["full_prompt_text"]
            }
            
        except Exception as e:
            logger.error(f"Failed to generate mystery prompt: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _save_prompt(self, prompt_data: dict) -> None:
        """Save generated prompt to covered_prompts.json"""
        try:
            # Load current data or initialize
            current_data = {}
            if self.covered_prompts_path.exists() and self.covered_prompts_path.stat().st_size > 0:
                with open(self.covered_prompts_path, 'r', encoding='utf-8') as f:
                    current_data = json.load(f)
            
            # Add new prompt
            current_data[prompt_data['topic_name']] = prompt_data['full_prompt_text']
            
            # Save updated data
            with open(self.covered_prompts_path, 'w', encoding='utf-8') as f:
                json.dump(current_data, f, indent=2)
                
            logger.info(f"Successfully saved new prompt to '{self.covered_prompts_path}'")
            
        except Exception as e:
            logger.error(f"Error saving prompt to JSON file: {e}")
            raise

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    
    print("Attempting to generate a new mystery prompt...")
    
    # Use the default path for standalone testing
    topic_gen = TopicGenerator()

    generated_prompt_data = topic_gen.generate_mystery_prompt()

    if generated_prompt_data["success"]:
        print("\n--- Successfully Generated Mystery Prompt ---")
        print(f"Topic Name: {generated_prompt_data['topic']}")
        print(f"Full Prompt Text: {generated_prompt_data['prompt']}")
    else:
        print("\n--- Failed to Generate Mystery Prompt ---")
        print(f"Error: {generated_prompt_data['error']}")
