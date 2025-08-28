#!/usr/bin/env python3
"""
Simple WhisperX test script for generating ASS subtitles
Tests with Verdant Whispers files using CPU and smaller model
"""

import os
import sys
import whisperx
import gc
from pathlib import Path

def test_whisperx_simple():
    """Test WhisperX with simple configuration"""
    
    # Configuration for CPU with smaller model
    device = "cpu"
    audio_file = "test_project/OUTPUT/the verdant whispers/final_audio_20250820_222123.wav"
    batch_size = 4  # Smaller batch for CPU
    compute_type = "int8"  # Lower precision for CPU
    model_name = "small.en"  # Smaller model for faster processing
    
    print("🎯 WhisperX Simple Test")
    print("=" * 50)
    print(f"📁 Audio file: {audio_file}")
    print(f"🖥️ Device: {device}")
    print(f"🧠 Model: {model_name}")
    print(f"⚙️ Compute type: {compute_type}")
    print(f"📦 Batch size: {batch_size}")
    print()
    
    # Check if audio file exists
    audio_path = Path(audio_file)
    if not audio_path.exists():
        print(f"❌ Audio file not found: {audio_path}")
        return False
    
    print(f"✅ Audio file found ({audio_path.stat().st_size / 1024 / 1024:.1f} MB)")
    
    try:
        print("\n🔄 Step 1: Loading WhisperX model...")
        # Load WhisperX model
        model = whisperx.load_model(model_name, device, compute_type=compute_type)
        print("✅ Model loaded successfully")
        
        print("\n🔄 Step 2: Loading and transcribing audio...")
        # Load audio
        audio = whisperx.load_audio(str(audio_path))
        print("✅ Audio loaded")
        
        # Transcribe
        result = model.transcribe(audio, batch_size=batch_size)
        print(f"✅ Initial transcription completed: {len(result.get('segments', []))} segments")
        
        # Clean up transcription model
        del model
        gc.collect()
        
        print("\n🔄 Step 3: Loading alignment model for word-level timing...")
        # Load alignment model
        model_a, metadata = whisperx.load_align_model(
            language_code=result["language"], 
            device=device
        )
        print("✅ Alignment model loaded")
        
        print("\n🔄 Step 4: Performing forced alignment...")
        # Perform alignment for word-level timestamps
        result = whisperx.align(
            result["segments"], 
            model_a, 
            metadata, 
            audio, 
            device, 
            return_char_alignments=False
        )
        print("✅ Alignment completed - word-level timestamps added")
        
        # Clean up alignment model
        del model_a
        gc.collect()
        
        print("\n📊 Results Summary:")
        print(f"   Language: {result.get('language', 'unknown')}")
        print(f"   Segments: {len(result.get('segments', []))}")
        
        # Count words with timing
        total_words = 0
        for segment in result.get('segments', []):
            if 'words' in segment:
                total_words += len(segment['words'])
        
        print(f"   Words with timing: {total_words}")
        
        # Show sample output
        print("\n📝 Sample segments with word timing:")
        for i, segment in enumerate(result.get('segments', [])[:3]):  # Show first 3 segments
            print(f"\n   Segment {i+1}: {segment.get('start', 0):.2f}s - {segment.get('end', 0):.2f}s")
            print(f"   Text: {segment.get('text', '').strip()}")
            if 'words' in segment and segment['words']:
                print(f"   Words: {len(segment['words'])} words with individual timing")
                # Show first few words
                for j, word in enumerate(segment['words'][:5]):
                    print(f"     {j+1}. '{word.get('word', '')}' ({word.get('start', 0):.2f}s-{word.get('end', 0):.2f}s)")
                if len(segment['words']) > 5:
                    print(f"     ... and {len(segment['words']) - 5} more words")
        
        print("\n🔄 Step 5: Generating simple ASS subtitle file...")
        
        # Generate simple ASS content
        ass_content = generate_simple_ass(result['segments'])
        
        # Save ASS file
        output_dir = audio_path.parent
        ass_filename = f"whisperx_word_highlight_{audio_path.stem}.ass"
        ass_path = output_dir / ass_filename
        
        with open(ass_path, 'w', encoding='utf-8') as f:
            f.write(ass_content)
        
        print(f"✅ ASS file saved: {ass_path}")
        print(f"   File size: {ass_path.stat().st_size / 1024:.1f} KB")
        
        # Also save JSON for debugging
        json_filename = f"whisperx_word_highlight_{audio_path.stem}.json"
        json_path = output_dir / json_filename
        
        import json
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print(f"✅ JSON debug file saved: {json_path}")
        
        print("\n🎉 WhisperX simple test completed successfully!")
        print(f"📁 Generated files:")
        print(f"   ASS subtitles: {ass_path}")
        print(f"   JSON data: {json_path}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error during WhisperX processing: {e}")
        import traceback
        traceback.print_exc()
        return False

def generate_simple_ass(segments):
    """Generate ASS subtitle content with word-level highlighting effects"""
    
    # Enhanced ASS header with highlighting styles
    header = """[Script Info]
Title: WhisperX Generated Subtitles with Word Highlighting
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,22,&Hffffff,&Hffffff,&H40000000,&H80000000,1,0,0,0,100,100,0,0,1,2,1,2,10,10,15,1
Style: Highlight,Arial,22,&H00ffff,&H00ffff,&H40000000,&H80000000,1,0,0,0,100,100,0,0,1,2,1,2,10,10,15,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    events = []
    
    for segment in segments:
        if not segment.get('text', '').strip():
            continue
            
        segment_start = segment.get('start', 0)
        segment_end = segment.get('end', 0)
        segment_text = segment.get('text', '').strip()
        
        # Get words with timing
        words = segment.get('words', [])
        
        if not words:
            # Fallback to segment-level subtitle if no word timing
            start_time = format_ass_time(segment_start)
            end_time = format_ass_time(segment_end)
            events.append(f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{segment_text}")
            continue
        
        # Create base text that shows for the entire segment
        start_time = format_ass_time(segment_start)
        end_time = format_ass_time(segment_end)
        events.append(f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{segment_text}")
        
        # Create word-level highlighting events
        for word_data in words:
            word_text = word_data.get('word', '').strip()
            word_start = word_data.get('start', segment_start)
            word_end = word_data.get('end', segment_end)
            
            if not word_text or word_start == word_end:
                continue
            
            # Create highlighted version of the entire segment with current word highlighted
            highlighted_text = create_highlighted_segment_text(words, word_data, segment_text)
            
            word_start_time = format_ass_time(word_start)
            word_end_time = format_ass_time(word_end)
            
            # Add highlighting event on layer 1 (above base text)
            events.append(f"Dialogue: 1,{word_start_time},{word_end_time},Default,,0,0,0,,{highlighted_text}")
    
    return header + "\n".join(events)

def create_highlighted_segment_text(words, current_word, segment_text):
    """Create text with current word highlighted in yellow"""
    highlighted_parts = []
    current_word_text = current_word.get('word', '').strip()
    
    for word_data in words:
        word_text = word_data.get('word', '').strip()
        if not word_text:
            continue
            
        if word_data == current_word:
            # Highlight current word in yellow/cyan
            highlighted_parts.append(f"{{\\c&H00ffff&\\b1}}{word_text}{{\\c&Hffffff&\\b0}}")
        else:
            # Keep other words in normal white
            highlighted_parts.append(word_text)
    
    return " ".join(highlighted_parts)

def format_ass_time(seconds):
    """Format time for ASS format (H:MM:SS.cc)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centiseconds = int((seconds % 1) * 100)
    
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"

if __name__ == "__main__":
    print("🚀 Starting WhisperX Simple Test...")
    
    # Change to script directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    success = test_whisperx_simple()
    
    if success:
        print("\n✅ Test completed successfully!")
        print("\nNext steps:")
        print("1. Check the generated ASS file")
        print("2. Test video creation with ASS subtitles")
        print("3. Compare with existing SRT subtitles")
    else:
        print("\n❌ Test failed!")
        print("Check error messages above for troubleshooting")