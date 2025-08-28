#!/usr/bin/env python3
"""Fix video creation for 'the thought imprint' story using existing files"""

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

def fix_thought_imprint_video():
    """Fix video creation for the thought imprint story"""
    print("🧠 Fixing Video Creation for 'The Thought Imprint' Story")
    print("=" * 70)
    
    # Target directory
    target_dir = Path("OUTPUT/the thought imprint")
    if not target_dir.exists():
        print(f"❌ Directory not found: {target_dir}")
        return False
    
    print(f"📁 Working in directory: {target_dir}")
    
    # Check for required files
    story_file = target_dir / "bedtime_story_20250827_081236.json"
    subtitle_file = target_dir / "final_audio_20250827_082611.ass"
    
    # Look for image files
    image_files = list(target_dir.glob("*.png")) + list(target_dir.glob("*.jpg"))
    
    print(f"📖 Story file: {story_file.name if story_file.exists() else 'NOT FOUND'}")
    print(f"🎵 Subtitle file: {subtitle_file.name if subtitle_file.exists() else 'NOT FOUND'}")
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
    
    # List found files
    print("\n📋 Found files:")
    for img in image_files:
        print(f"   🖼️  {img.name}")
    
    # Load story data
    try:
        with open(story_file, 'r', encoding='utf-8') as f:
            story_data = json.load(f)
        print(f"\n✅ Story data loaded: {story_data.get('video_title', 'Untitled')}")
        
        # Show chapters info
        chapters = story_data.get("chapters", [])
        if chapters:
            print(f"📚 Chapters: {len(chapters)}")
            for i, chapter in enumerate(chapters):
                duration = chapter.get("duration", 10.0)
                print(f"   Chapter {i+1}: {duration:.1f}s")
    except Exception as e:
        print(f"❌ Error loading story data: {e}")
        return False
    
    # Create image metadata for video creation
    images = []
    scene_durations = []
    
    # Get scene durations from audio files
    scene_audio_files = list(target_dir.glob("scene_*.wav"))
    scene_audio_files.sort(key=lambda x: int(x.stem.split('_')[1]))  # Sort by scene number
    
    print(f"🎵 Found {len(scene_audio_files)} scene audio files")
    
    # Calculate durations from audio files (rough estimate based on file size)
    # WAV files are typically 16-bit, 44.1kHz, mono = ~88KB per second
    for audio_file in scene_audio_files:
        file_size = audio_file.stat().st_size
        # Rough estimate: 88KB per second for 16-bit, 44.1kHz, mono WAV
        estimated_duration = file_size / (88 * 1024)  # Convert to seconds
        scene_durations.append(estimated_duration)
    
    print(f"📊 Calculated {len(scene_durations)} scene durations")
    
    # Create image metadata
    for i, image_path in enumerate(image_files):
        images.append({
            "image_path": str(image_path),
            "scene_index": i,
            "duration": scene_durations[i] if i < len(scene_durations) else 10.0
        })
    
    print(f"\n📊 Created {len(images)} image entries with durations")
    for i, img in enumerate(images):
        print(f"   Image {i+1}: {Path(img['image_path']).name} - {img['duration']:.1f}s")
    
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
            final_audio_path=target_dir / "final_audio_20250827_082611.wav",  # Use the actual audio file
            subtitle_path=subtitle_file
        )
        
        if video_result and "video_file" in video_result:
            print(f"\n🎉 Video created successfully!")
            print(f"📁 Video file: {video_result['video_file']}")
            print(f"⏱️  Duration: {video_result.get('metadata', {}).get('duration', 'Unknown')}s")
            
            # Show final video path
            final_video_path = Path(video_result['video_file'])
            if final_video_path.exists():
                size_mb = final_video_path.stat().st_size / (1024 * 1024)
                print(f"💾 File size: {size_mb:.1f} MB")
            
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
    print("🚀 Fix Thought Imprint Video Script")
    print("=" * 70)
    
    success = fix_thought_imprint_video()
    
    if success:
        print("\n🎉 Video creation completed successfully!")
        print("✅ The thought imprint video is now ready")
        print("📍 Check the OUTPUT directory for the final video")
    else:
        print("\n❌ Video creation failed!")
        print("⚠️ Check the errors above and ensure all required files exist")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
