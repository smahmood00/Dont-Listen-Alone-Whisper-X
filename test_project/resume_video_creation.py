#!/usr/bin/env python3
"""Resume video creation from existing pipeline files"""

import logging
import json
import os
from pathlib import Path
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def resume_video_creation():
    """Resume video creation from existing pipeline files"""
    print("🎬 Resuming Video Creation from Existing Files")
    print("=" * 60)
    
    # Find the most recent output directory
    output_dir = Path("OUTPUT")
    if not output_dir.exists():
        print("❌ OUTPUT directory not found")
        return False
    
    # Look for directories with generated content
    story_dirs = []
    for item in output_dir.iterdir():
        if item.is_dir() and item.name != "assets":
            # Check if it has the necessary files
            story_file = item / "story.json"
            audio_file = item / "final_audio_20250827_082611.ass"  # Based on your file
            if story_file.exists() and audio_file.exists():
                story_dirs.append(item)
    
    if not story_dirs:
        print("❌ No story directories with required files found")
        return False
    
    # Use the most recent one (you can modify this logic)
    target_dir = story_dirs[0]
    print(f"📁 Using story directory: {target_dir.name}")
    
    # Check for required files
    story_file = target_dir / "story.json"
    subtitle_file = target_dir / "final_audio_20250827_082611.ass"
    
    # Look for image files
    image_files = list(target_dir.glob("*.png")) + list(target_dir.glob("*.jpg"))
    
    print(f"📖 Story file: {story_file.name}")
    print(f"🎵 Subtitle file: {subtitle_file.name}")
    print(f"🖼️  Image files found: {len(image_files)}")
    
    if not story_file.exists():
        print("❌ Story file not found")
        return False
    
    if not subtitle_file.exists():
        print("❌ Subtitle file not found")
        return False
    
    if not image_files:
        print("❌ No image files found")
        return False
    
    # Load story data
    try:
        with open(story_file, 'r', encoding='utf-8') as f:
            story_data = json.load(f)
        print(f"✅ Story data loaded: {story_data.get('video_title', 'Untitled')}")
    except Exception as e:
        print(f"❌ Error loading story data: {e}")
        return False
    
    # Create image metadata for video creation
    images = []
    scene_durations = []
    
    # Estimate scene durations based on story chapters
    chapters = story_data.get("chapters", [])
    if chapters:
        # Use chapter durations if available
        for chapter in chapters:
            duration = chapter.get("duration", 10.0)  # Default 10 seconds
            scene_durations.append(duration)
    else:
        # Default duration per image
        default_duration = 10.0
        scene_durations = [default_duration] * len(image_files)
    
    # Create image metadata
    for i, image_path in enumerate(image_files):
        images.append({
            "image_path": str(image_path),
            "scene_index": i,
            "duration": scene_durations[i] if i < len(scene_durations) else 10.0
        })
    
    print(f"📊 Created {len(images)} image entries with durations")
    
    # Now create the video using the existing components
    try:
        print("\n🎥 Starting video creation...")
        
        # Import the video creator
        from src.bedtime_video_creator import BedtimeVideoCreator
        
        # Initialize video creator
        video_creator = BedtimeVideoCreator(output_dir=target_dir)
        print("✅ Video creator initialized")
        
        # Create video with existing subtitle file
        video_result = video_creator.process_bedtime_video(
            images=images,
            scene_durations=scene_durations,
            final_audio_path=subtitle_file,  # Using subtitle file as audio path for now
            subtitle_path=subtitle_file
        )
        
        if video_result and "video_file" in video_result:
            print(f"🎉 Video created successfully!")
            print(f"📁 Video file: {video_result['video_file']}")
            print(f"⏱️  Duration: {video_result.get('metadata', {}).get('duration', 'Unknown')}s")
            return True
        else:
            print("❌ Video creation failed")
            return False
            
    except Exception as e:
        print(f"❌ Error during video creation: {e}")
        logger.exception("Video creation error")
        return False

def main():
    """Main function"""
    print("🚀 Resume Video Creation Script")
    print("=" * 60)
    
    success = resume_video_creation()
    
    if success:
        print("\n🎉 Video creation completed successfully!")
        print("✅ You can now find the video in the OUTPUT directory")
    else:
        print("\n❌ Video creation failed!")
        print("⚠️ Check the errors above and ensure all required files exist")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
