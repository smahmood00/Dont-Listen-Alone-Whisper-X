import json
import logging
import time
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import shutil

from google import genai
from google.genai import types
from PIL import Image

from .config import (
    GEMINI_API_KEYS,
    IMAGE_MODEL,
    FILE_PATTERNS,
    BEDTIME_SETTINGS # This can be renamed to HORROR_SETTINGS if you create a new config
)
from .base import BaseComponent
from .utils import retry_with_backoff, rate_limiter

logger = logging.getLogger(__name__)

class BedtimeImageGenerator(BaseComponent):
    """Generates terrifying, black and white images for a horror YouTube channel using the Google Gemini API."""
    
    def __init__(self, output_dir: Optional[Path] = None):
        super().__init__(output_dir)
        self.api_clients = []
        for api_key in GEMINI_API_KEYS:
            client = genai.Client(api_key=api_key)
            self.api_clients.append(client)
        self.current_client_idx = 0
        
        # Optimized settings for bedtime content
        self.max_workers = len(self.api_clients)
        self.batch_size = len(self.api_clients)
        self.batch_delay = 6  # 6 seconds between batches (10 RPM limit)
        
        # Initialize fallback image
        self.fallback_image_path = Path(__file__).parent.parent / "assets" / "fallback.png"
        if not self.fallback_image_path.exists():
            logger.warning(f"Fallback image not found at {self.fallback_image_path}")
        
        logger.info(f"Initialized BedtimeImageGenerator with {self.max_workers} API clients")

    def _get_next_client(self) -> genai.Client:
        """Get next available API client using round-robin"""
        client = self.api_clients[self.current_client_idx]
        self.current_client_idx = (self.current_client_idx + 1) % len(self.api_clients)
        return client

    def _enhance_historical_prompt(self, scene: Dict[str, Any]) -> str:
        """
        Enhance an image prompt to generate a dramatic, black and white, cinematic manga/webtoon style image.
        
        Args:
            scene: Scene data with the base `image_prompt`.
            
        Returns:
            An enhanced prompt optimized for generating high-quality graphic novel style visuals.
        """
        base_prompt = scene["image_prompt"]
        
        enhanced_prompt = f"""
        Create a cinematic, black and white image in a modern manga/webtoon style for a story video.
        
        Base Scene: "{base_prompt}"
        
        CRITICAL REQUIREMENTS:
        - **Art Form**: Japanese manga / Korean webtoon illustration. The image must look like a panel from a high-quality graphic novel, not a photograph.
        - **Color Palette**: Strictly black and white (monochromatic grayscale). No other colors.
        - **Line Art**: The image must have clean, sharp, and confident black line art with varied line weight (thicker for outlines, thinner for details).
        - **Characters**: Characters should be shown from the back, so that their face is not visible.
        
        STYLE REQUIREMENTS:
        - **Shading**: High-contrast cel shading. Use solid blocks of gray and heavy, solid black fills for deep, dramatic shadows. Avoid smooth, soft gradients.
        - **Lighting**: Dramatic, high-contrast, cinematic lighting, often from a single strong source to create a "film noir" aesthetic.
        - **Aesthetic**: Think 'cinematic graphic novel', 'story-driven webtoon', or 'moody anime still'. The final result should be clean and illustrative.
        
        ATMOSPHERE REQUIREMENTS:
        - **Mood**: Atmospheric, melancholic, and can be tense or mysterious depending on the scene.
        - **Emotion**: Focus on conveying the characters' emotions through expressions and body language.
        - **Composition**: Use cinematic framing like close-ups on faces, medium shots, and establishing shots to tell a story effectively.
        
        TECHNICAL REQUIREMENTS:
        - **Resolution**: Exactly 2560x1440 pixels (16:9 aspect ratio for YouTube).
        - **Clarity**: The image should be sharp and clear, without photographic effects like film grain or excessive blur.
        
        ART STYLE TAGS: black and white, manga, anime style, webtoon, graphic novel illustration, monochromatic, high contrast, clean line art, cel shading, cinematic, atmospheric, film noir lighting, expressive characters.
        """
        
        return enhanced_prompt


    def _use_fallback_image(self, scene_number: int) -> Dict[str, Any]:
        """
        Copies a fallback image to the output directory when image generation fails.
        
        Args:
            scene_number: The scene number for consistent naming.
            
        Returns:
            A dictionary containing metadata for the fallback image.
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        image_filename = FILE_PATTERNS["image"].format(
            scene_number=scene_number,
            timestamp=timestamp
        )
        target_path = self.output_dir / image_filename
        
        if self.fallback_image_path.exists():
            shutil.copy2(self.fallback_image_path, target_path)
            image = Image.open(target_path)
            
            metadata = {
                "scene_number": scene_number,
                "image_path": str(target_path),
                "original_prompt": "Fallback image used",
                "enhanced_prompt": "Fallback image used",
                "description": "Fallback horror image used due to a generation failure.",
                "timestamp": timestamp,
                "generation_time": 0.0,
                "image_size": image.size,
                "horror_optimized": True,
                "is_fallback": True
            }
            
            logger.warning(f"Using fallback image for scene {scene_number}. Copied to {target_path}")
            return metadata
        else:
            logger.error(f"FATAL: Fallback image not found at {self.fallback_image_path} and generation failed.")
            raise RuntimeError(f"Fallback image not found at {self.fallback_image_path}")


    @retry_with_backoff(max_retries=3, base_delay=2.0)
    @rate_limiter(calls=1, period=6.0)
    def _generate_single_image(self, scene: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a single bedtime image with retry logic and rate limiting
        
        Args:
            scene: Scene data with image_prompt and scene_number
            
        Returns:
            Dictionary with image data and metadata
        """
        client = self._get_next_client()
        start_time = time.time()
        scene_number = scene["scene_number"]
        
        logger.info(f"Generating bedtime image for scene {scene_number}...")

        try:
            # Enhance prompt for bedtime content
            enhanced_prompt = self._enhance_historical_prompt(scene)
            
            response = client.models.generate_content(
                model=IMAGE_MODEL,
                contents=enhanced_prompt,
                config=types.GenerateContentConfig(
                    response_modalities=['TEXT', 'IMAGE'],
                    temperature=0.4,  # Lower temperature for more consistent, calming results
                )
            )

            if not response or not response.candidates or not response.candidates[0].content:
                return self._use_fallback_image(scene_number)

            # Extract image data
            image_data = None
            description = None
            content = response.candidates[0].content
            
            if not hasattr(content, 'parts') or not content.parts:
                return self._use_fallback_image(scene_number)

            for part in content.parts:
                if hasattr(part, 'text') and part.text is not None:
                    description = part.text
                elif hasattr(part, 'inline_data') and part.inline_data is not None and hasattr(part.inline_data, 'data'):
                    image_bytes = part.inline_data.data
                    if not isinstance(image_bytes, bytes):
                        return self._use_fallback_image(scene_number)
                    image = Image.open(BytesIO(image_bytes))
                    # Convert to RGB if needed
                    if image.mode != 'RGB':
                        image = image.convert('RGB')
                    image_data = image

            if image_data is None:
                return self._use_fallback_image(scene_number)

            # Save image
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            image_filename = FILE_PATTERNS["image"].format(
                scene_number=scene_number,
                timestamp=timestamp
            )
            image_path = self.output_dir / image_filename
            image_data.save(image_path, quality=95, optimize=True)

            generation_time = time.time() - start_time
            logger.info(f"Bedtime image for scene {scene_number} generated in {generation_time:.2f}s")

            metadata = {
                "scene_number": scene_number,
                "image_path": str(image_path),
                "original_prompt": scene["image_prompt"],
                "enhanced_prompt": enhanced_prompt,
                "description": description,
                "timestamp": timestamp,
                "generation_time": generation_time,
                "image_size": image_data.size,
                "bedtime_optimized": True,
                "is_fallback": False
            }

            return metadata

        except Exception as e:
            logger.error(f"Error generating bedtime image for scene {scene_number}: {str(e)}")
            return self._use_fallback_image(scene_number)

    async def generate_bedtime_images(self, scenes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate multiple bedtime images in parallel
        
        Args:
            scenes: List of scene data with image prompts
            
        Returns:
            List of metadata dictionaries for generated images
        """
        logger.info(f"Generating {len(scenes)} bedtime images...")
        
        # Process scenes in parallel batches
        async def process_batch(batch_scenes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = []
                for scene in batch_scenes:
                    futures.append(
                        executor.submit(self._generate_single_image, scene)
                    )
                return [f.result() for f in futures]

        # Split scenes into batches and process
        results = []
        for i in range(0, len(scenes), self.batch_size):
            batch = scenes[i:i + self.batch_size]
            batch_results = await process_batch(batch)
            results.extend(batch_results)
            
            # Apply rate limiting between batches
            if i + self.batch_size < len(scenes):
                logger.info(f"Completed batch {i//self.batch_size + 1}, waiting {self.batch_delay}s before next batch...")
                await asyncio.sleep(self.batch_delay)

        return results

    def process_scenes(self, scenes: List[Dict[str, Any]], **kwargs) -> Dict[str, Any]:
        """Process scenes to generate bedtime-appropriate images
        
        Args:
            scenes: List of scene data with image prompts
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with image generation results and metadata
        """
        logger.info(f"Processing {len(scenes)} scenes for bedtime image generation...")
        
        # Generate images using parallel processing
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            results = loop.run_until_complete(self.generate_bedtime_images(scenes))
            
            # Calculate statistics
            total_generation_time = sum(result["generation_time"] for result in results)
            avg_generation_time = total_generation_time / len(results) if results else 0
            
            # Create metadata
            metadata = {
                "timestamp": self.get_timestamp(),
                "scene_count": len(scenes),
                "total_generation_time": total_generation_time,
                "avg_generation_time": avg_generation_time,
                "bedtime_optimized": True,
                "style_settings": {
                    "color_palette": "soft_pastels",
                    "atmosphere": "calming_twilight",
                    "style": "storybook_illustration"
                }
            }
            
            return {
                "images": results,
                "metadata": metadata
            }
            
        finally:
            loop.close()

    def test(self) -> bool:
        """Test the bedtime image generator"""
        logger.info("[BedtimeImageGenerator] Running tests...")
        
        try:
            # Create test scenes
            test_scenes = [
                {
                    "scene_number": 1,
                    "image_prompt": "A peaceful moonlit garden with soft flowers and gentle shadows, perfect for bedtime viewing"
                },
                {
                    "scene_number": 2,
                    "image_prompt": "A cozy cottage with warm light glowing from windows, surrounded by sleepy trees"
                }
            ]
            
            # Process test scenes
            result = self.process_scenes(test_scenes)
            
            # Verify results
            if "images" not in result:
                raise ValueError("Missing images in result")
            
            if len(result["images"]) != 2:
                raise ValueError("Expected 2 images")
            
            # Check if image files exist
            for image_result in result["images"]:
                image_path = Path(image_result["image_path"])
                if not image_path.exists():
                    raise ValueError(f"Image file not found: {image_path}")
                
                # Verify bedtime optimization
                if not image_result.get("bedtime_optimized", False):
                    raise ValueError("Image not marked as bedtime optimized")
            
            logger.info(f"[BedtimeImageGenerator] Test passed - generated {len(result['images'])} bedtime images")
            return True
            
        except Exception as e:
            logger.error(f"[BedtimeImageGenerator] Test failed: {str(e)}")
            return False

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    
    # Test the generator
    generator = BedtimeImageGenerator()
    
    if generator.test():
        print("✅ BedtimeImageGenerator test passed!")
    else:
        print("❌ BedtimeImageGenerator test failed!") 