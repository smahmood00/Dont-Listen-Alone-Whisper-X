#!/usr/bin/env python3
"""
Generate video from Cohesion Blight scenes with WhisperX subtitles
"""

import sys
import os
import logging
from pathlib import Path
import subprocess
import json

# Add the test_project directory to Python path
sys.path.insert(0, str(Path(__file__).parent / "test_project"))

from src.bedtime_video_creator import BedtimeVideoCreator
from src.config import OUTPUT_DIR, PAN_SETTINGS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_audio_duration(audio_path: Path) -> float:
    """Get duration of audio file using ffprobe"""
    try:
        cmd = [
            "ffprobe",
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(audio_path)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        return float(result.stdout.strip())
        
    except (subprocess.CalledProcessError, ValueError) as e:
        logger.error(f"Failed to get duration for {audio_path}: {e}")
        return 3.0  # Default fallback duration

def generate_whisperx_subtitles(audio_path: Path, output_dir: Path) -> Path:
    """Generate WhisperX subtitles using Python API with word-level timing"""
    logger.info(f"Generating WhisperX subtitles for: {audio_path}")
    
    try:
        import whisperx
        import gc
        
        # CPU Optimization: Balanced configuration for speed while leaving resources for other apps
        device = "cpu"  # CPU-only for stability
        compute_type = "int8"  # Lower precision = faster processing
        batch_size = 8  # INCREASED batch size for faster processing
        
        # Set CPU threading for balanced performance - leave cores for other apps
        import os
        import multiprocessing
        cpu_count = multiprocessing.cpu_count()
        # Use 75% of available cores, minimum 2, maximum 6 for balanced performance
        optimal_threads = max(2, min(6, int(cpu_count * 0.75)))
        os.environ['OMP_NUM_THREADS'] = str(optimal_threads)
        os.environ['MKL_NUM_THREADS'] = str(optimal_threads)
        os.environ['NUMEXPR_MAX_THREADS'] = str(optimal_threads)
        
        logger.info("Loading WhisperX model...")
        # 1. Load model and transcribe with batching
        model = whisperx.load_model("small.en", device, compute_type=compute_type)
        
        logger.info("Loading audio file...")
        audio = whisperx.load_audio(str(audio_path))
        
        logger.info("Transcribing audio with WhisperX...")
        result = model.transcribe(audio, batch_size=batch_size)
        
        logger.info(f"Initial transcription completed, found {len(result['segments'])} segments")
        
        # Clean up model to free memory
        del model
        gc.collect()
        
        logger.info("Loading alignment model for word-level timing...")
        # 2. Align whisper output for precise word-level timing
        model_a, metadata = whisperx.load_align_model(
            language_code=result["language"], 
            device=device
        )
        
        logger.info("Performing alignment for word-level timing...")
        # Align with word-level timing (this gives us the precise word timestamps)
        result = whisperx.align(
            result["segments"], 
            model_a, 
            metadata, 
            audio, 
            device, 
            return_char_alignments=False  # We want word-level, not character-level
        )
        
        logger.info(f"Alignment completed with word-level timing")
        
        # Clean up alignment model
        del model_a
        gc.collect()
        
        # Save the JSON result with word-level timing
        json_output_path = output_dir / f"{audio_path.stem}.json"
        with open(json_output_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved JSON with word-level timing: {json_output_path}")
        
        # Convert to ASS format for better subtitle support
        ass_output_path = output_dir / f"{audio_path.stem}.ass"
        if convert_whisperx_to_ass(result, ass_output_path):
            logger.info(f"Generated ASS subtitle file: {ass_output_path}")
            return ass_output_path
        else:
            logger.warning("Failed to generate ASS file, checking for alternatives")
            return None
            
    except ImportError as e:
        logger.error(f"WhisperX import failed: {e}")
        logger.error("Make sure WhisperX is installed: pip install whisperx")
        return None
    except Exception as e:
        logger.error(f"WhisperX processing failed: {e}")
        import traceback
        traceback.print_exc()
        return None

def convert_whisperx_to_ass(whisperx_result: dict, output_path: Path) -> bool:
    """Convert WhisperX result with word-level timing to ASS format with word highlighting"""
    try:
        logger.info(f"Converting WhisperX result to ASS format: {output_path}")
        
        # ASS file header with styling for word highlighting
        ass_content = """[Script Info]
Title: WhisperX Generated Subtitles
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,28,&Hffffff,&Hffffff,&H40000000,&H80000000,0,0,0,0,100,100,0,0,3,2,1,2,50,50,50,1
Style: Highlight,Arial Black,28,&H00ffff,&H00ffff,&H40000000,&H80000000,1,0,0,0,100,100,0,0,3,2,1,2,50,50,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        
        # Process segments with word-level timing for highlighting
        for segment in whisperx_result.get('segments', []):
            words = segment.get('words', [])
            if not words:
                # Fallback to segment-level timing if no word-level data
                start = segment.get('start', 0)
                end = segment.get('end', 0)
                text = segment.get('text', '').strip()
                if text:
                    start_time = format_ass_time(start)
                    end_time = format_ass_time(end)
                    ass_content += f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{text}\n"
                continue
            
            # Group words into subtitle lines (6-8 words per line)
            line_words = []
            line_start = None
            line_end = None
            
            for i, word_data in enumerate(words):
                word = word_data.get('word', '').strip()
                start = word_data.get('start', 0)
                end = word_data.get('end', 0)
                
                if line_start is None:
                    line_start = start
                
                line_words.append({
                    'word': word,
                    'start': start,
                    'end': end
                })
                line_end = end
                
                # Create lines based on word count or natural pauses
                should_break = (
                    len(line_words) >= 7 or  # Max 7 words per line for readability
                    (i < len(words) - 1 and words[i + 1].get('start', 0) - end > 1.0) or  # Long pause
                    i == len(words) - 1  # Last word
                )
                
                if should_break and line_words:
                    # Create word-by-word highlighting for this line
                    ass_content = create_word_highlighting_events(ass_content, line_words, line_start, line_end)
                    
                    # Reset for next line
                    line_words = []
                    line_start = None
        
        # Write ASS file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(ass_content)
        
        logger.info(f"Successfully created ASS file with word-level highlighting: {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to convert to ASS format: {e}")
        return False

def create_word_highlighting_events(ass_content: str, line_words: list, line_start: float, line_end: float) -> str:
    """Create CPU-optimized karaoke-style word highlighting - fast processing, zero flickering"""
    if not line_words:
        return ass_content
    
    # Speed Optimization: Pre-calculate all timing values
    # Single event per line = minimal CPU overhead + zero flickering
    
    # Build karaoke text with optimized timing calculations
    karaoke_parts = []
    current_time = line_start
    
    for i, word_info in enumerate(line_words):
        word = word_info['word']
        word_start = word_info['start']
        word_end = word_info['end']
        
        # Speed optimization: batch timing calculations
        if word_start > current_time:
            delay_ms = int((word_start - current_time) * 100)
            if delay_ms > 0:
                karaoke_parts.append(f"{{\\k{delay_ms}}}")
        
        # Duration for this word highlighting (optimized calculation)
        word_duration_ms = int((word_end - word_start) * 100)
        
        # Fast karaoke highlighting: yellow during timing, then white
        karaoke_parts.append(f"{{\\c&H00ffff&\\k{word_duration_ms}}}{word}{{\\c&Hffffff&}}")
        
        # Add space efficiently (except for last word)
        if i < len(line_words) - 1:
            karaoke_parts.append(" ")
        
        current_time = word_end
    
    # Speed optimization: single string join operation
    karaoke_text = "".join(karaoke_parts)
    
    # Create single stable dialogue event - maximum speed + zero flickering
    line_start_time = format_ass_time(line_start)
    line_end_time = format_ass_time(line_end)
    
    # Single event = no overlaps, no flickering, maximum processing speed
    ass_content += f"Dialogue: 0,{line_start_time},{line_end_time},Default,,0,0,0,,{karaoke_text}\n"
    
    return ass_content

def format_ass_time(seconds: float) -> str:
    """Convert seconds to ASS time format (H:MM:SS.CC)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centiseconds = int((seconds % 1) * 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"

def main():
    """Main function to generate video with WhisperX subtitles"""
    
    # Define paths - switch to verdant whispers for testing
    verdant_whispers_dir = OUTPUT_DIR / "the verdant whispers"
    
    if not verdant_whispers_dir.exists():
        logger.error(f"Verdant whispers directory not found: {verdant_whispers_dir}")
        return
    
    logger.info(f"Using verdant whispers directory: {verdant_whispers_dir}")
    
    # Find final audio file
    final_audio_files = list(verdant_whispers_dir.glob("final_audio_*.wav"))
    if not final_audio_files:
        logger.error("No final audio file found in verdant whispers directory")
        return
    
    final_audio_path = max(final_audio_files, key=lambda p: p.stat().st_mtime)
    logger.info(f"Using final audio: {final_audio_path}")
    
    # Find scene images and audio files
    scene_images = []
    scene_durations = []
    
    # Get all scene PNG files
    scene_files = sorted(verdant_whispers_dir.glob("scene_*.png"))
    logger.info(f"Found {len(scene_files)} scene images")
    
    for scene_file in scene_files:
        # Extract scene number from filename
        scene_name = scene_file.stem.split('_')[1]  # Extract "001" from "scene_001_timestamp"
        
        # Find corresponding audio file
        scene_audio_files = list(verdant_whispers_dir.glob(f"scene_{scene_name}_*.wav"))
        if scene_audio_files:
            scene_audio = max(scene_audio_files, key=lambda p: p.stat().st_mtime)
            duration = get_audio_duration(scene_audio)
            
            scene_images.append({
                "scene_number": int(scene_name),
                "image_path": str(scene_file)
            })
            scene_durations.append(duration)
            
            logger.info(f"Scene {scene_name}: {scene_file.name} ({duration:.2f}s)")
        else:
            logger.warning(f"No audio file found for scene {scene_name}")
    
    if not scene_images:
        logger.error("No scene images found")
        return
    
    logger.info(f"Total scenes: {len(scene_images)}")
    logger.info(f"Total duration: {sum(scene_durations):.2f} seconds")
    
    # Generate WhisperX subtitles
    subtitle_path = generate_whisperx_subtitles(final_audio_path, verdant_whispers_dir)
    
    # Create video creator
    video_creator = BedtimeVideoCreator(output_dir=verdant_whispers_dir)
    
    logger.info("Starting video generation with pan effects...")
    logger.info(f"Pan settings: {PAN_SETTINGS}")
    
    try:
        # Generate video with subtitles
        result = video_creator.process_bedtime_video(
            images=scene_images,
            scene_durations=scene_durations,
            final_audio_path=final_audio_path,
            subtitle_path=subtitle_path
        )
        
        video_path = result["video_file"]
        metadata = result["metadata"]
        
        logger.info("=" * 60)
        logger.info("VIDEO GENERATION COMPLETED SUCCESSFULLY!")
        logger.info("=" * 60)
        logger.info(f"Video file: {video_path}")
        logger.info(f"Video duration: {metadata['duration']:.2f} seconds")
        logger.info(f"Scene count: {metadata['scene_count']}")
        logger.info(f"Pan effects: {'Enabled' if metadata['pan_effects']['enabled'] else 'Disabled'}")
        logger.info(f"Subtitles: {'Included' if metadata['has_subtitles'] else 'Not included'}")
        
        if metadata['pan_effects']['enabled']:
            logger.info(f"Pan FPS: {metadata['pan_effects']['fps']}")
            logger.info(f"Pan distance: {metadata['pan_effects']['pan_distance']}px")
            logger.info(f"Scale dimensions: {metadata['pan_effects']['scale_dimensions']}")
        
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Video generation failed: {e}")
        raise

if __name__ == "__main__":
    main()