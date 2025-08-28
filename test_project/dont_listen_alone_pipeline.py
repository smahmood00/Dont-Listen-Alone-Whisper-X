#!/usr/bin/env python3
"""
Don't Listen Alone WhisperX - Integrated Pipeline
Complete video generation with optimized anti-flickering subtitles
"""

import logging
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.bedtime_video_creator import BedtimeVideoCreator
from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)

class DontListenAlonePipeline:
    """Simplified pipeline - WhisperX now integrated directly into BedtimeVideoCreator"""
    
    def __init__(self, output_dir: Optional[Path] = None):
        """Initialize the simplified pipeline with integrated WhisperX"""
        self.output_dir = output_dir or OUTPUT_DIR
        # BedtimeVideoCreator now has WhisperX integrated - no separate wrapper needed!
        self.video_creator = BedtimeVideoCreator(output_dir=self.output_dir)
        
        # Configure logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        logger.info("Don't Listen Alone Pipeline initialized")
    
    def create_bedtime_video_with_subtitles(self,
                                          story_name: str,
                                          images: List[Dict[str, Any]],
                                          scene_durations: List[float],
                                          final_audio_path: Path) -> Dict[str, Any]:
        """
        Complete bedtime video creation with optimized anti-flickering subtitles
        
        Args:
            story_name: Name of the story (e.g., "the verdant whispers")
            images: List of scene image metadata
            scene_durations: Duration for each scene
            final_audio_path: Path to final audio file
            
        Returns:
            Dictionary with video path and metadata
        """
        logger.info(f"Creating bedtime video: {story_name}")
        logger.info(f"Scenes: {len(images)}, Total duration: {sum(scene_durations):.2f}s")
        
        story_output_dir = self.output_dir / story_name
        story_output_dir.mkdir(exist_ok=True)
        
        try:
            # Step 1: Create video with integrated anti-flickering subtitles
            # BedtimeVideoCreator now automatically generates optimized WhisperX subtitles!
            logger.info("🎬 Creating video with integrated anti-flickering subtitles...")
            result = self.video_creator.process_bedtime_video(
                images=images,
                scene_durations=scene_durations,
                final_audio_path=final_audio_path
                # No subtitle_path needed - automatically generated with anti-flickering!
            )
            
            # Step 2: Add integration metadata
            result["integration_metadata"] = {
                "story_name": story_name,
                "whisperx_integrated": True,
                "anti_flickering_automatic": True,
                "subtitle_format": "karaoke_ass",
                "cpu_optimized": True,
                "pipeline_version": "v2.0_integrated"
            }
            
            logger.info("🎉 Complete bedtime video created successfully!")
            return result
            
        except Exception as e:
            logger.error(f"❌ Pipeline failed: {e}")
            raise
    
    def create_story_from_directory(self, story_directory: Path) -> Dict[str, Any]:
        """
        Create video from a story directory (auto-detect files)
        
        Args:
            story_directory: Directory containing story assets
            
        Returns:
            Dictionary with video path and metadata
        """
        story_name = story_directory.name
        logger.info(f"Auto-creating story: {story_name}")
        
        # Find final audio
        final_audio_files = list(story_directory.glob("final_audio_*.wav"))
        if not final_audio_files:
            raise FileNotFoundError(f"No final audio found in {story_directory}")
        
        final_audio_path = max(final_audio_files, key=lambda p: p.stat().st_mtime)
        
        # Find scene images and durations
        scene_files = sorted(story_directory.glob("scene_*.png"))
        images = []
        scene_durations = []
        
        for scene_file in scene_files:
            scene_name = scene_file.stem.split('_')[1]  # Extract scene number
            
            # Find corresponding audio file for duration
            scene_audio_files = list(story_directory.glob(f"scene_{scene_name}_*.wav"))
            if scene_audio_files:
                scene_audio = max(scene_audio_files, key=lambda p: p.stat().st_mtime)
                duration = self._get_audio_duration(scene_audio)
                
                images.append({
                    "scene_number": int(scene_name),
                    "image_path": str(scene_file)
                })
                scene_durations.append(duration)
                
                logger.info(f"Scene {scene_name}: {scene_file.name} ({duration:.2f}s)")
        
        if not images:
            raise FileNotFoundError(f"No scene images found in {story_directory}")
        
        # Create the complete video
        return self.create_bedtime_video_with_subtitles(
            story_name=story_name,
            images=images,
            scene_durations=scene_durations,
            final_audio_path=final_audio_path
        )
    
    def _get_audio_duration(self, audio_path: Path) -> float:
        """Get audio duration using ffprobe"""
        import subprocess
        
        try:
            cmd = [
                "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return float(result.stdout.strip())
            
        except (subprocess.CalledProcessError, ValueError):
            return 3.0  # Default fallback


def main():
    """Example usage of the integrated pipeline"""
    pipeline = DontListenAlonePipeline()
    
    # Example 1: Auto-process from directory
    verdant_whispers_dir = Path("OUTPUT/the verdant whispers")
    if verdant_whispers_dir.exists():
        result = pipeline.create_story_from_directory(verdant_whispers_dir)
        print(f"✅ Video created: {result['video_file']}")
    
    # Example 2: Manual processing
    # result = pipeline.create_bedtime_video_with_subtitles(
    #     story_name="my_story",
    #     images=[...],
    #     scene_durations=[...],
    #     final_audio_path=Path("final_audio.wav")
    # )


if __name__ == "__main__":
    main()