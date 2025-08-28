import logging
import sys
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.bedtime_video_creator import BedtimeVideoCreator
from src.config import OUTPUT_DIR, FILE_PATTERNS, PAN_SETTINGS
from src.utils import get_audio_duration  # New import for accurate audio duration

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_final_video():
    """Create final video from existing files in the output directory"""
    logger.info("🎬 Starting final video creation process...")
    
    # Get timestamp for output file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Find output directory
    output_dir = Path(OUTPUT_DIR)
    logger.info(f"📁 Using output directory: {output_dir}")
    
    # Check for intermediate videos in the axiom blight directory
    axiom_blight_dir = Path("/Users/sanjana/Desktop/Dont Listen Alone WhisperX/test_project/OUTPUT/the axiom blight")
    intermediate_videos = sorted(axiom_blight_dir.glob("intermediate_*.mp4"))
    if intermediate_videos:
        logger.info(f"📼 Using existing intermediate videos: {len(intermediate_videos)} files")
        
        # Find final audio in the axiom blight directory
        final_audio_files = sorted(axiom_blight_dir.glob("final_audio_*.wav"))
        if not final_audio_files:
            logger.error("❌ No final audio file found!")
            return False
        
        # Initialize video creator
        video_creator = BedtimeVideoCreator(output_dir=axiom_blight_dir)
        
        # Create video from intermediate files
        try:
            logger.info("🎥 Creating final video from intermediate files...")
            
            # Need to define these variables before using them
            final_audio_path = final_audio_files[-1]  # Use latest final audio
            logger.info(f"🎵 Using final audio: {final_audio_path.name}")
            
            # Check for subtitle files (optional) in the axiom blight directory
            subtitle_files = list(axiom_blight_dir.glob("*.srt")) + list(axiom_blight_dir.glob("*.ass"))
            subtitle_files.sort()
            subtitle_path = subtitle_files[-1] if subtitle_files else None
            if subtitle_path:
                logger.info(f"📜 Using subtitles: {subtitle_path.name}")
            
            result = video_creator._combine_videos(
                video_files=intermediate_videos,
                final_audio_path=final_audio_path,
                subtitle_path=subtitle_path
            )
            
            if result:
                logger.info(f"✅ Final video created successfully: {result}")
                return True
            else:
                logger.error("❌ Failed to create final video from intermediates")
                return False
        except Exception as e:
            logger.error(f"❌ Video creation from intermediates failed: {e}")
            return False
    else:
        # Prepare image metadata
        images = []
        for i, image_file in enumerate(image_files):
            images.append({
                "scene_number": i + 1,
                "image_path": str(image_file)
            })
    
    # Find scene durations from audio files in the axiom blight directory
    audio_files = sorted(axiom_blight_dir.glob("scene_*.wav"))
    if not audio_files:
        logger.error("❌ No audio files found!")
        return False
    
    # Get durations from audio files
    scene_durations = []
    for audio_file in audio_files:
        try:
            # Use the audio duration utility
            duration = get_audio_duration(audio_file)
            scene_durations.append(duration)
        except Exception as e:
            logger.warning(f"Failed to get duration for {audio_file}: {e}")
            scene_durations.append(5.0)  # Default duration
    
    # Find final audio in the axiom blight directory
    final_audio_files = sorted(axiom_blight_dir.glob("final_audio_*.wav"))
    if not final_audio_files:
        logger.error("❌ No final audio file found!")
        return False
    
    # Initialize video creator
    video_creator = BedtimeVideoCreator(output_dir=axiom_blight_dir)
    
    # Create video from intermediate files
    try:
        logger.info("🎥 Creating final video from intermediate files...")
        
        # Need to define these variables before using them
        final_audio_path = final_audio_files[-1]  # Use latest final audio
        logger.info(f"🎵 Using final audio: {final_audio_path.name}")
        
        # Check for subtitle files (optional) in the axiom blight directory
        subtitle_files = sorted(axiom_blight_dir.glob("*.srt") + axiom_blight_dir.glob("*.ass"))
        subtitle_path = subtitle_files[-1] if subtitle_files else None
        if subtitle_path:
            logger.info(f"📜 Using subtitles: {subtitle_path.name}")
        
        result = video_creator._combine_videos(
            video_files=intermediate_videos,
            final_audio_path=final_audio_path,
            subtitle_path=subtitle_path
        )
        
        if result:
            logger.info(f"✅ Final video created successfully: {result}")
            return True
        else:
            logger.error("❌ Failed to create final video from intermediates")
            return False
    except Exception as e:
        logger.error(f"❌ Video creation from intermediates failed: {e}")
        return False
    
    # Create final video
    try:
        logger.info(f"🎥 Creating final video with {len(images)} scenes...")
        
        result = video_creator.process_bedtime_video(
            images=images,
            scene_durations=scene_durations,
            final_audio_path=final_audio_path,
            subtitle_path=subtitle_path
        )
        
        if result and "video_file" in result:
            logger.info(f"✅ Final video created successfully: {result['video_file']}")
            logger.info(f"📊 Video duration: {result['metadata']['duration']:.2f}s")
            return True
        else:
            logger.error("❌ Failed to create final video")
            return False
    except Exception as e:
        logger.error(f"❌ Video creation failed: {e}")
        return False

if __name__ == "__main__":
    success = create_final_video()
    if success:
        logger.info("🎉 Final video creation completed successfully!")
    else:
        logger.error("❌ Final video creation failed")
        sys.exit(1)