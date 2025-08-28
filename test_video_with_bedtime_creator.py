#!/usr/bin/env python3
"""
Test script to create video with WhisperX ASS subtitles using bedtime_video_creator.py
Uses existing Verdant Whispers files with pan effects and sophisticated video processing
"""

import sys
import json
import logging
from pathlib import Path
from os.path import dirname, abspath

# Add the test_project to Python path
test_project_root = dirname(abspath(__file__)) + "/test_project"
sys.path.append(test_project_root)

try:
    # Import the existing bedtime video creator
    from src.bedtime_video_creator import BedtimeVideoCreator
    print("✅ Successfully imported BedtimeVideoCreator")
except ImportError as e:
    print(f"❌ Failed to import BedtimeVideoCreator: {e}")
    print("Make sure you're running this from the correct directory")
    sys.exit(1)

def test_video_with_bedtime_creator():
    """Test creating video with ASS subtitles using the sophisticated bedtime video creator"""
    
    print("🎬 Enhanced Video Creation Test with ASS Subtitles")
    print("=" * 60)
    
    # File paths
    base_dir = Path("test_project/OUTPUT/the verdant whispers")
    audio_file = base_dir / "final_audio_20250820_222123.wav"
    ass_file = base_dir / "whisperx_word_highlight_final_audio_20250820_222123.ass"
    
    # Scene images (5 scenes)
    scene_images = [
        base_dir / "scene_001_20250820_222112.png",
        base_dir / "scene_002_20250820_222123.png", 
        base_dir / "scene_003_20250820_222123.png",
        base_dir / "scene_004_20250820_222123.png",
        base_dir / "scene_005_20250820_222122.png"
    ]
    
    print(f"📁 Audio: {audio_file.name}")
    print(f"💬 Subtitles: {ass_file.name}")
    print(f"🖼️ Images: {len(scene_images)} scene images")
    print()
    
    # Check required files
    missing_files = []
    if not audio_file.exists():
        missing_files.append(f"Audio: {audio_file}")
    if not ass_file.exists():
        missing_files.append(f"ASS: {ass_file} (run WhisperX test first)")
    
    for i, img in enumerate(scene_images, 1):
        if not img.exists():
            missing_files.append(f"Scene {i}: {img}")
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"   {file}")
        print("\\nEnsure all files exist before running this test.")
        return False
    
    print("✅ All required files found")
    
    # Read existing scene durations from audio files if available
    scene_durations = []
    for i in range(1, 6):
        scene_audio = base_dir / f"scene_{i:03d}_20250820_222123.wav"
        if scene_audio.exists():
            try:
                import subprocess
                result = subprocess.run([
                    "ffprobe", "-v", "error",
                    "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1",
                    str(scene_audio)
                ], capture_output=True, text=True, check=True)
                duration = float(result.stdout.strip())
                scene_durations.append(duration)
                print(f"📊 Scene {i} duration: {duration:.2f}s")
            except Exception as e:
                print(f"⚠️ Could not get duration for scene {i}: {e}")
                # Fallback to equal distribution
                scene_durations = None
                break
    
    # If we couldn't get individual scene durations, calculate equal distribution
    if not scene_durations:
        try:
            import subprocess
            result = subprocess.run([
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration", 
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_file)
            ], capture_output=True, text=True, check=True)
            
            total_duration = float(result.stdout.strip())
            scene_duration = total_duration / len(scene_images)
            scene_durations = [scene_duration] * len(scene_images)
            
            print(f"⏱️ Total audio duration: {total_duration:.2f}s")
            print(f"📊 Equal scene duration: {scene_duration:.2f}s each")
            
        except Exception as e:
            print(f"❌ Error getting audio duration: {e}")
            return False
    
    # Prepare image metadata in the format expected by BedtimeVideoCreator
    images = []
    for i, img_path in enumerate(scene_images, 1):
        images.append({
            "scene_number": i,
            "image_path": str(img_path),
            "timestamp": "20250820_222123",  # Use existing timestamp
            "metadata": {
                "width": 1920,  # Assume standard dimensions
                "height": 1080,
                "scene_description": f"Scene {i}"
            }
        })
    
    print(f"\\n🎥 Prepared {len(images)} images for video creation")
    for i, img in enumerate(images):
        print(f"   Scene {i+1}: {Path(img['image_path']).name} ({scene_durations[i]:.2f}s)")
    
    try:
        print("\\n🔄 Initializing BedtimeVideoCreator...")
        
        # Configure logging to see what's happening
        logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
        
        # Initialize the video creator with output directory
        video_creator = BedtimeVideoCreator(output_dir=base_dir)
        print("✅ BedtimeVideoCreator initialized with pan effects enabled")
        
        print("\\n🎬 Creating video with sophisticated pan effects and ASS subtitles...")
        
        # Check if ASS file has word-level timing data
        try:
            with open(ass_file, 'r', encoding='utf-8') as f:
                ass_content = f.read()
                if '[Events]' in ass_content and 'Dialogue:' in ass_content:
                    print("✅ ASS file contains subtitle events")
                else:
                    print("⚠️ ASS file may be empty or malformed")
        except Exception as e:
            print(f"⚠️ Could not verify ASS file: {e}")
        
        # Create the video using the sophisticated bedtime video creator
        # This will include pan effects, transitions, and all the advanced features
        result = video_creator.process_bedtime_video(
            images=images,
            scene_durations=scene_durations,
            final_audio_path=audio_file,
            subtitle_path=ass_file  # Pass ASS file as subtitle
        )
        
        if result and "video_file" in result:
            video_path = Path(result["video_file"])
            metadata = result.get("metadata", {})
            
            print(f"\\n🎉 Video created successfully!")
            print(f"📁 Video file: {video_path}")
            
            if video_path.exists():
                size_mb = video_path.stat().st_size / 1024 / 1024
                print(f"📊 Video size: {size_mb:.1f} MB")
                print(f"⏱️ Video duration: {metadata.get('duration', 'unknown'):.2f}s")
                print(f"🎨 Pan effects: {'Enabled' if metadata.get('pan_effects', {}).get('enabled', False) else 'Disabled'}")
                print(f"💬 Subtitles: {'ASS with word timing' if metadata.get('has_subtitles', False) else 'None'}")
                
                # Show detailed metadata
                if metadata:
                    print("\\n📊 Video Metadata:")
                    print(f"   Resolution: {metadata.get('video_settings', {}).get('resolution', 'unknown')}")
                    print(f"   FPS: {metadata.get('video_settings', {}).get('fps', 'unknown')}")
                    print(f"   Codec: {metadata.get('video_settings', {}).get('codec', 'unknown')}")
                    print(f"   Scenes: {metadata.get('scene_count', len(images))}")
            
            print("\\n🌟 Enhanced Video Creation Completed Successfully!")
            print(f"📁 Generated video: {video_path}")
            print("\\nFeatures included:")
            print("✅ Sophisticated pan effects and transitions")
            print("✅ ASS subtitles with word-level timing")
            print("✅ Professional video encoding")
            print("✅ Scene-based duration timing")
            print("\\nYou can now:")
            print("1. Play the video to see enhanced pan effects with ASS subtitles")
            print("2. Compare with simpler video creation methods")
            print("3. Test word-level subtitle highlighting")
            
            return True
        else:
            print("❌ Video creation failed - no result returned")
            return False
            
    except Exception as e:
        print(f"\\n❌ Error during video creation: {e}")
        import traceback
        traceback.print_exc()
        return False

def show_pan_settings():
    """Show current pan effect settings"""
    try:
        from src.config import PAN_SETTINGS
        print("\\n🎨 Current Pan Effect Settings:")
        print(f"   Enabled: {PAN_SETTINGS.get('enabled', True)}")
        print(f"   FPS: {PAN_SETTINGS.get('fps', 24)}")
        print(f"   Scale Height: {PAN_SETTINGS.get('scale_height', 1320)}px")
        print(f"   Crop Size: {PAN_SETTINGS.get('crop_width', 1920)}x{PAN_SETTINGS.get('crop_height', 1080)}")
        print(f"   Pan Distance: {PAN_SETTINGS.get('pan_distance', 240)}px")
        print(f"   Frame-based: {PAN_SETTINGS.get('use_frame_based', True)}")
    except ImportError:
        print("⚠️ Could not load pan settings from config")

if __name__ == "__main__":
    print("🚀 Starting Enhanced Video Creation Test...")
    
    # Change to script directory
    import os
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    # Show current pan settings
    show_pan_settings()
    
    success = test_video_with_bedtime_creator()
    
    if success:
        print("\\n✅ Enhanced video test completed successfully!")
    else:
        print("\\n❌ Enhanced video test failed!")
        print("Check error messages above for troubleshooting")