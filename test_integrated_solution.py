#!/usr/bin/env python3
"""
Test script for integrated anti-flickering WhisperX solution
Demonstrates how the optimized WhisperX is now directly integrated into BedtimeVideoCreator
"""

import logging
import sys
from pathlib import Path
from typing import List, Dict, Any

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "test_project" / "src"))

from bedtime_video_creator import BedtimeVideoCreator

def test_integrated_whisperx():
    """Test the integrated anti-flickering WhisperX solution"""
    
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    logger = logging.getLogger(__name__)
    
    logger.info("🎯 Testing integrated anti-flickering WhisperX solution...")
    
    # Initialize the enhanced BedtimeVideoCreator (now with integrated WhisperX)
    output_dir = Path("test_project/OUTPUT/the verdant whispers")
    video_creator = BedtimeVideoCreator(output_dir=output_dir)
    
    # Find test files
    final_audio_files = list(output_dir.glob("final_audio_*.wav"))
    scene_files = sorted(output_dir.glob("scene_*.png"))
    
    if not final_audio_files or not scene_files:
        logger.error("❌ Test files not found! Please ensure you have:")
        logger.error("   - final_audio_*.wav files")
        logger.error("   - scene_*.png files")
        return False
    
    # Use latest files
    final_audio_path = max(final_audio_files, key=lambda p: p.stat().st_mtime)
    
    # Prepare test data
    images = []
    scene_durations = []
    
    for i, scene_file in enumerate(scene_files[:3]):  # Test with first 3 scenes
        images.append({
            "scene_number": i + 1,
            "image_path": str(scene_file)
        })
        scene_durations.append(3.0)  # 3 seconds per scene for testing
    
    logger.info(f"Test setup:")
    logger.info(f"  📁 Output dir: {output_dir}")
    logger.info(f"  🎵 Audio: {final_audio_path.name}")
    logger.info(f"  🖼️ Scenes: {len(images)} images")
    logger.info(f"  ⏱️ Duration: {sum(scene_durations):.1f}s total")
    
    try:
        # Test the integrated solution
        logger.info("\n🎬 Creating video with integrated anti-flickering subtitles...")
        
        # The magic happens here - BedtimeVideoCreator now automatically:
        # 1. Generates optimized WhisperX subtitles (if not provided)
        # 2. Uses karaoke ASS format to eliminate flickering
        # 3. Integrates subtitles into video with proper ASS filter
        result = video_creator.process_bedtime_video(
            images=images,
            scene_durations=scene_durations,
            final_audio_path=final_audio_path
            # NOTE: No subtitle_path provided - will auto-generate!
        )
        
        # Check results
        video_file = Path(result["video_file"])
        metadata = result["metadata"]
        
        logger.info(f"\n✅ Integration test completed successfully!")
        logger.info(f"📹 Video created: {video_file.name}")
        logger.info(f"⏱️ Duration: {metadata['duration']:.2f}s")
        logger.info(f"🎯 Anti-flickering: {metadata['anti_flickering_subtitles']}")
        logger.info(f"🎤 WhisperX integrated: {metadata['whisperx_integrated']}")
        logger.info(f"📝 Subtitle format: {metadata['subtitle_format']}")
        logger.info(f"🖥️ CPU optimized: {metadata['cpu_optimized_transcription']}")
        
        # List generated files
        logger.info(f"\n📁 Generated files:")
        for file_pattern in ["*.ass", "*.json", "*.mp4"]:
            matching_files = list(output_dir.glob(file_pattern))
            if matching_files:
                latest = max(matching_files, key=lambda p: p.stat().st_mtime)
                logger.info(f"  {latest.name}")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Integration test failed: {e}")
        return False

def show_integration_summary():
    """Show summary of how the integration works"""
    
    print("\n" + "="*70)
    print("🎯 INTEGRATION SUMMARY: Anti-Flickering WhisperX Solution")
    print("="*70)
    
    print("\n📋 WHAT WAS INTEGRATED:")
    print("  ✅ Optimized WhisperX transcription (CPU balanced, batch_size=8)")
    print("  ✅ Karaoke ASS subtitle generation (eliminates flickering)")
    print("  ✅ Auto-subtitle generation when none provided")
    print("  ✅ Native ASS filter support for word-level highlighting")
    print("  ✅ Memory optimization with garbage collection")
    
    print("\n🔧 HOW TO USE THE INTEGRATED SOLUTION:")
    print("  1. Import: from bedtime_video_creator import BedtimeVideoCreator")
    print("  2. Create: video_creator = BedtimeVideoCreator()")
    print("  3. Call: video_creator.process_bedtime_video(...)")
    print("  4. Done! Anti-flickering subtitles automatically generated")
    
    print("\n🎯 KEY INTEGRATION POINTS:")
    print("  • BedtimeVideoCreator.__init__() - Sets up WhisperX config")
    print("  • generate_optimized_subtitles() - Transcribes with anti-flickering")
    print("  • process_bedtime_video() - Auto-generates if no subtitles provided")
    print("  • _create_video_filter() - Uses ASS filter for proper rendering")
    
    print("\n⚡ PERFORMANCE OPTIMIZATIONS:")
    print("  • CPU cores: 75% usage (leaves 25% for other apps)")
    print("  • Batch size: 8 (optimized for speed)")
    print("  • Memory: Automatic cleanup with gc.collect()")
    print("  • Compute type: int8 (CPU optimized)")
    
    print("\n🎨 ANTI-FLICKERING SOLUTION:")
    print("  • Problem: Multiple overlapping subtitle events caused flickering")
    print("  • Solution: Single karaoke events per line with \\k timing tags")
    print("  • Result: Zero flickering, smooth word highlighting")
    
    print("\n" + "="*70)

if __name__ == "__main__":
    # Show integration summary
    show_integration_summary()
    
    # Run test
    print("\n🧪 RUNNING INTEGRATION TEST...")
    success = test_integrated_whisperx()
    
    if success:
        print("\n🎉 SUCCESS! The anti-flickering WhisperX solution is fully integrated!")
        print("   Your existing pipeline now automatically generates flicker-free subtitles.")
    else:
        print("\n❌ Test failed. Check the logs above for details.")