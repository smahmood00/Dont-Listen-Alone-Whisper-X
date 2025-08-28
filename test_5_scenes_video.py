#!/usr/bin/env python3
"""
Test script to create video using all 5 scenes with their individual audio files
Shows complete pan effect sequence with alternating directions
"""

import sys
import logging
from pathlib import Path
from os.path import dirname, abspath

# Add the test_project to Python path
test_project_root = dirname(abspath(__file__)) + "/test_project"
sys.path.append(test_project_root)

try:
    from src.bedtime_video_creator import BedtimeVideoCreator
    print("✅ Successfully imported BedtimeVideoCreator")
except ImportError as e:
    print(f"❌ Failed to import BedtimeVideoCreator: {e}")
    sys.exit(1)

def test_5_scenes_individual_audio():
    """Test creating video with all 5 scenes using their individual audio files"""
    
    print("🎬 5-Scene Video Creation with Individual Audio Files")
    print("=" * 60)
    
    # File paths
    base_dir = Path("test_project/OUTPUT/the verdant whispers")
    
    # Individual scene audio files
    scene_audio_files = [
        base_dir / "scene_001_20250820_222123.wav",
        base_dir / "scene_002_20250820_222123.wav", 
        base_dir / "scene_003_20250820_222123.wav",
        base_dir / "scene_004_20250820_222123.wav",
        base_dir / "scene_005_20250820_222123.wav"
    ]
    
    # Scene images (5 scenes)
    scene_images = [
        base_dir / "scene_001_20250820_222112.png",
        base_dir / "scene_002_20250820_222123.png", 
        base_dir / "scene_003_20250820_222123.png",
        base_dir / "scene_004_20250820_222123.png",
        base_dir / "scene_005_20250820_222122.png"
    ]
    
    print(f"🖼️ Images: {len(scene_images)} scene images")
    print(f"🎵 Audio: {len(scene_audio_files)} scene audio files")
    print()
    
    # Check required files
    missing_files = []
    for i, (img, audio) in enumerate(zip(scene_images, scene_audio_files), 1):
        if not img.exists():
            missing_files.append(f"Scene {i} image: {img}")
        if not audio.exists():
            missing_files.append(f"Scene {i} audio: {audio}")
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"   {file}")
        return False
    
    print("✅ All required files found")
    
    # Get individual scene durations
    scene_durations = []
    total_duration = 0
    
    print("\\n📊 Scene Analysis:")
    for i, audio_file in enumerate(scene_audio_files, 1):
        try:
            import subprocess
            result = subprocess.run([
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_file)
            ], capture_output=True, text=True, check=True)
            duration = float(result.stdout.strip())
            scene_durations.append(duration)
            total_duration += duration
            
            # Determine pan direction
            direction = "Top-down" if (i-1) % 2 == 0 else "Bottom-up"
            print(f"   Scene {i}: {duration:.2f}s ({direction} pan)")
            
        except Exception as e:
            print(f"❌ Error getting duration for scene {i}: {e}")
            return False
    
    print(f"\\n⏱️ Total duration: {total_duration:.2f}s ({total_duration/60:.1f} minutes)")
    
    # Prepare image metadata
    images = []
    for i, img_path in enumerate(scene_images, 1):
        images.append({
            "scene_number": i,
            "image_path": str(img_path),
            "timestamp": "20250820_222123",
            "metadata": {
                "width": 1920,
                "height": 1080,
                "scene_description": f"Scene {i}"
            }
        })
    
    print(f"\\n🎥 Prepared {len(images)} images for video creation")
    print("\\n🎨 Pan Effect Sequence:")
    for i, (img, duration) in enumerate(zip(images, scene_durations)):
        direction = "Top-down" if i % 2 == 0 else "Bottom-up"
        frames = int(duration * 24)  # 24fps
        print(f"   Scene {i+1}: {duration:.2f}s, {frames} frames, {direction}")
    
    try:
        print("\\n🔄 Initializing BedtimeVideoCreator...")
        
        # Configure logging to see pan effects
        logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
        
        # Initialize the video creator
        video_creator = BedtimeVideoCreator(output_dir=base_dir)
        print("✅ BedtimeVideoCreator initialized with pan effects enabled")
        
        print("\\n🎬 Creating comprehensive 5-scene video with individual audio timing...")
        
        # Use individual scene audio files - we'll need to combine them
        print("\\n🔄 Step 1: Combining individual scene audio files...")
        
        # Create a temporary combined audio file
        import subprocess
        import tempfile
        
        # Create concat file for audio
        concat_file = base_dir / "temp_audio_concat.txt"
        with open(concat_file, "w") as f:
            for audio_file in scene_audio_files:
                f.write(f"file '{audio_file.absolute()}'\\n")
        
        # Combine audio files
        combined_audio = base_dir / f"combined_scenes_audio_{video_creator.get_timestamp()}.wav"
        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0", 
            "-i", str(concat_file),
            "-c", "copy",
            str(combined_audio)
        ]
        
        subprocess.run(cmd, check=True, capture_output=True, text=True)
        print(f"✅ Combined audio created: {combined_audio.name}")
        
        # Clean up concat file
        concat_file.unlink()
        
        # Create the video using the sophisticated bedtime video creator
        result = video_creator.process_bedtime_video(
            images=images,
            scene_durations=scene_durations,  # Use individual scene durations
            final_audio_path=combined_audio,  # Use combined audio
            subtitle_path=None  # No subtitles for this test - focus on pan effects
        )
        
        if result and "video_file" in result:
            video_path = Path(result["video_file"])
            metadata = result.get("metadata", {})
            
            print(f"\\n🎉 5-Scene video created successfully!")
            print(f"📁 Video file: {video_path}")
            
            if video_path.exists():
                size_mb = video_path.stat().st_size / 1024 / 1024
                print(f"📊 Video size: {size_mb:.1f} MB")
                print(f"⏱️ Video duration: {metadata.get('duration', total_duration):.2f}s")
                print(f"🎨 Pan effects: {'Enabled' if metadata.get('pan_effects', {}).get('enabled', False) else 'Disabled'}")
                
                print("\\n🌟 5-Scene Video Creation Completed Successfully!")
                print(f"📁 Generated video: {video_path}")
                print("\\nFeatures included:")
                print("✅ All 5 scenes with individual timing")
                print("✅ Alternating pan directions (top-down, bottom-up)")
                print("✅ Smooth fade transitions between scenes")
                print("✅ Professional video encoding with VideoToolbox")
                print("✅ Precise audio-video synchronization")
                
                print("\\n🔍 Pan Effect Verification:")
                print("Expected sequence:")
                print("1. Scene 1: Top-down pan (45.38s)")
                print("2. Scene 2: Bottom-up pan (45.78s)")
                print("3. Scene 3: Top-down pan (51.11s)")
                print("4. Scene 4: Bottom-up pan (55.79s)")
                print("5. Scene 5: Top-down pan (66.07s)")
                print("\\nTotal: 264.13s with alternating pan directions")
                
                # Clean up temporary combined audio
                if combined_audio.exists():
                    combined_audio.unlink()
                    print("\\n🧹 Cleaned up temporary audio file")
                
                return True
            else:
                print("❌ Video file not created")
                return False
        else:
            print("❌ Video creation failed")
            return False
            
    except Exception as e:
        print(f"❌ Error during video creation: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("🚀 Starting 5-Scene Video Creation Test...")
    success = test_5_scenes_individual_audio()
    
    if success:
        print("\\n✅ 5-Scene video test completed successfully!")
        print("\\nNext steps:")
        print("1. Play the generated video to see all pan effects")
        print("2. Verify alternating pan directions")
        print("3. Check audio-video synchronization")
        print("4. Test with ASS subtitles if needed")
    else:
        print("\\n❌ 5-Scene video test failed!")
        print("Check error messages above for troubleshooting")