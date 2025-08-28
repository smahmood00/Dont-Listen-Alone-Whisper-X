import logging
import time
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
from io import BytesIO
import json

from google import genai
from google.genai import types
from PIL import Image

from .config import (
    GEMINI_API_KEYS,
    IMAGE_MODEL,
    FILE_PATTERNS
)
from .base import BaseComponent
from .utils import retry_with_backoff, rate_limiter

logger = logging.getLogger(__name__)

class ThumbnailGenerator(BaseComponent):
    """Generates YouTube thumbnails using Google Gemini API"""
    
    def __init__(self, output_dir: Optional[Path] = None):
        super().__init__(output_dir)
        self._setup_api()
        
    def _setup_api(self) -> None:
        """Setup Gemini API with first available key"""
        for api_key in GEMINI_API_KEYS:
            try:
                self.client = genai.Client(api_key=api_key)
                logger.info("Successfully initialized Gemini API for thumbnail generation")
                return
            except Exception as e:
                logger.warning(f"Failed to initialize with key: {str(e)}")
        raise RuntimeError("Failed to initialize Gemini API with any key")
        
    def _create_thumbnail_prompt(self, thumbnail_description: str, thumbnail_hook_text: str, story_outline: Dict[str, Any]) -> str:
        """Create an optimized prompt for YouTube thumbnail generation

        Args:
            thumbnail_description: Description for the thumbnail
            thumbnail_hook_text: Hook text for the thumbnail
            story_outline: Complete story outline for context

        Returns:
            Enhanced prompt for thumbnail generation
        """
        # Extract useful context from the story outline
        video_title = story_outline.get("video_title", "Whispers of History")
      

        # Create a YouTube-optimized thumbnail prompt with full context
        enhanced_prompt = f"""
        Create a captivating, high-CTR YouTube thumbnail for the "Dont Listen Alone" channel's video titled:
        "{video_title}"

        The thumbnail is a visual representation of this scene: "{thumbnail_description}"
        It must include the hook text: "{thumbnail_hook_text}"

        **STYLE REQUIREMENTS:**
        - **Color**: Strictly black and white (monochrome). Absolutely no color.
        - **Lighting**: High contrast, stark, and cinematic. Use deep, oppressive shadows and sharp highlights (chiaroscuro) to create drama and mystery.
        - **Texture**: Add a subtle film grain effect for a gritty, unsettling, analog feel.
        - **Realism**: Photorealistic. The final image should look like a high-quality cinematic still from a horror film.
        
        **CHARACTER REQUIREMENTS:**
        - The figure must be a **close-up shot**.
        - The figure wears period-appropriate clothing for the historical setting.
        - The figure's mouth and nose **MUST be completely hidden by a mask**. Only the eyes should be visible.
        - The eyes should be a key focus, conveying fear, mystery, or malice.

        **TEXT OVERLAY REQUIREMENTS:**
        - The **ONLY** text on the image is: **"{thumbnail_hook_text}"**. It must appear exactly once.
        - The text must be in **ALL CAPS**.
        - Use a **very large, bold, strong classic serif font**, similar in style to Cinzel (elegant, powerful).
        - Place the text **prominently at the TOP-MIDDLE** of the image, perfectly centered horizontally. Do not let it touch the edges.
        - Ensure the text is exceptionally clear and readable with **maximum contrast** against the background (e.g., bright white text with a heavy black outline or drop shadow).
        - **CRITICAL:** The text **MUST be layered clearly ON TOP of all other visual elements**. No part of the character, background, or any other effect should overlap or obscure the text.

        **FINAL CHECKS:**
        - **Aspect Ratio**: 16:9 (for YouTube).
        - **No Extra Words**: Do not include any instructional words like "Hook", "Font", "Cinzel", "Text", "top", "middle", "image", "description", etc., in the final image. The image must contain ONLY the visual scene and the hook phrase "{thumbnail_hook_text}".

        IMPORTANT: After generating the image, please describe what 3-word hook text you included in the thumbnail.
        """
        return enhanced_prompt

    @retry_with_backoff(max_retries=3, base_delay=2.0)
    @rate_limiter(calls=1, period=6.0)
    def _generate_thumbnail(self, thumbnail_prompt: str) -> Dict[str, Any]:
        """Generate a YouTube thumbnail with retry logic
        
        Args:
            thumbnail_prompt: Enhanced prompt for thumbnail generation
            
        Returns:
            Dictionary with thumbnail data and metadata
        """
        start_time = time.time()
        
        logger.info("Generating YouTube thumbnail...")

        try:
            response = self.client.models.generate_content(
                model=IMAGE_MODEL,
                contents=thumbnail_prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE'],
                    temperature=0.7,  # Higher temperature for more creative hooks
                )
            )

            if not response or not response.candidates or not response.candidates[0].content:
                raise RuntimeError("No thumbnail generated")

            # Extract image data
            image_data = None
            description = None
            content = response.candidates[0].content
            
            if not hasattr(content, 'parts') or not content.parts:
                raise RuntimeError("Response content has no parts")

            for part in content.parts:
                if hasattr(part, 'text') and part.text is not None:
                    description = part.text
                elif hasattr(part, 'inline_data') and part.inline_data is not None and hasattr(part.inline_data, 'data'):
                    image_bytes = part.inline_data.data
                    if not isinstance(image_bytes, bytes):
                        raise RuntimeError("Invalid image data type")
                    image = Image.open(BytesIO(image_bytes))
                    # Convert to RGB if needed
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                    image_data = image

            if image_data is None:
                raise RuntimeError("No image data in response")

            # Save thumbnail
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            thumbnail_filename = FILE_PATTERNS["thumbnail"].format(
                timestamp=timestamp
            )
            thumbnail_path = self.output_dir / thumbnail_filename
            image_data.save(thumbnail_path, quality=95, optimize=True)

            generation_time = time.time() - start_time
            logger.info(f"YouTube thumbnail generated in {generation_time:.2f}s")
            
            # Extract the hook text from the model's description
            hook_text = ""
            if description:
                # Look for patterns like "The 3-word hook used is", "I included the hook", etc.
                description_lower = description.lower()
                hook_patterns = [
                    "3-word hook", "three-word hook", "hook text", "hook phrase",
                    "included the text", "text included", "text in the image"
                ]
                
                for pattern in hook_patterns:
                    if pattern in description_lower:
                        # Find sentences containing the pattern
                        sentences = [s.strip() for s in description.split(".")]
                        for sentence in sentences:
                            if pattern in sentence.lower():
                                # Look for text in quotes or all caps words
                                if '"' in sentence:
                                    # Extract text between quotes
                                    start = sentence.find('"')
                                    end = sentence.find('"', start + 1)
                                    if start != -1 and end != -1:
                                        hook_text = sentence[start+1:end].strip()
                                        break
                                else:
                                    # Look for 3 consecutive uppercase words
                                    words = sentence.split()
                                    uppercase_words = [w for w in words if w.isupper() and len(w) > 1]
                                    if len(uppercase_words) >= 3:
                                        hook_text = " ".join(uppercase_words[:3])
                                        break
                    
                    if hook_text:
                        break
                        
                # If still no hook found, look for any 3 consecutive uppercase words in the entire description
                if not hook_text:
                    words = description.split()
                    uppercase_words = [w for w in words if w.isupper() and len(w) > 1]
                    if len(uppercase_words) >= 3:
                        hook_text = " ".join(uppercase_words[:3])
            
            if hook_text:
                logger.info(f"Model-generated hook text: '{hook_text}'")
            else:
                logger.warning("Could not extract hook text from model description")

            metadata = {
                "thumbnail_path": str(thumbnail_path),
                "description": description,
                "timestamp": timestamp,
                "generation_time": generation_time,
                "image_size": image_data.size,
                "thumbnail_hook_text": hook_text
            }

            return metadata

        except Exception as e:
            logger.error(f"Error generating YouTube thumbnail: {str(e)}")
            raise

    def process(self, story_result: Dict[str, Any], **kwargs) -> Dict[str, Any]:
        """Process story result to generate a YouTube thumbnail
        
        Args:
            story_result: Result from story generation step
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with thumbnail generation results and metadata
        """
        try:
            # Extract thumbnail description and story outline
            story_data = story_result.get("story_data", {})
            metadata = story_result.get("metadata", {})
            
            # Get the full story outline from metadata
            outline = metadata.get("outline", {})
            
            # If outline is empty, try to load it from the outline file
            if not outline and "outline_file" in story_result:
                try:
                    outline_file = story_result["outline_file"]
                    logger.info(f"Loading story outline from {outline_file}")
                    with open(outline_file, "r", encoding="utf-8") as f:
                        outline = json.load(f)
                except Exception as e:
                    logger.warning(f"Failed to load outline file: {e}")
            
            # If still no outline, use story data
            if not outline:
                outline = story_data
            
            thumbnail_description = story_data.get("thumbnail_description", "")
            if not thumbnail_description:
                logger.warning("No thumbnail description found, using default")
                thumbnail_description = "Ancient history scene for YouTube thumbnail"
            
            # Extract thumbnail hook text from story data
            thumbnail_hook_text = story_data.get("thumbnail_hook_text", "")
            if not thumbnail_hook_text:
                logger.warning("No thumbnail hook text found, using default")
                thumbnail_hook_text = "ANCIENT MYSTERY"
            
            # Create enhanced prompt with full outline context
            thumbnail_prompt = self._create_thumbnail_prompt(thumbnail_description, thumbnail_hook_text, outline)
            
            # Generate thumbnail
            thumbnail_result = self._generate_thumbnail(thumbnail_prompt)
            
            # Return result
            return {
                "success": True,
                "thumbnail_file": thumbnail_result["thumbnail_path"],
                "metadata": {
                    "description": thumbnail_result["description"],
                    "generation_time": thumbnail_result["generation_time"],
                    "timestamp": thumbnail_result["timestamp"],
                    "image_size": thumbnail_result["image_size"],
                    "thumbnail_hook_text": thumbnail_result.get("thumbnail_hook_text", "")
                }
            }
            
        except Exception as e:
            logger.error(f"Thumbnail generation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def test(self) -> bool:
        """Test the thumbnail generator
        
        Returns:
            True if test passes, False otherwise
        """
        logger.info("[ThumbnailGenerator] Running tests...")
        
        try:
            # Create a simple test prompt
            test_prompt = """
            Create a YouTube thumbnail for an ancient history video about the Roman Empire.
            The thumbnail should feature ancient Roman architecture with dramatic lighting.
            """
            
            # Generate a test thumbnail
            result = self._generate_thumbnail(test_prompt)
            
            if result and "thumbnail_path" in result:
                logger.info(f"Test successful! Generated thumbnail: {result['thumbnail_path']}")
                return True
            else:
                logger.error("Test failed: Incomplete result")
                return False
                
        except Exception as e:
            logger.error(f"Test failed with error: {str(e)}")
            return False 