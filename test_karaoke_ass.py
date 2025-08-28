#!/usr/bin/env python3
"""
Quick test for karaoke-style ASS subtitle generation
"""

import json
from pathlib import Path

def format_ass_time(seconds: float) -> str:
    """Convert seconds to ASS time format (H:MM:SS.CC)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centiseconds = int((seconds % 1) * 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"

def create_karaoke_ass_test():
    """Create a test ASS file with karaoke timing"""
    
    # Load the WhisperX JSON data
    json_path = Path("/Users/sanjana/Desktop/Dont Listen Alone WhisperX/test_project/OUTPUT/the verdant whispers/final_audio_20250820_222123.json")
    
    with open(json_path, 'r', encoding='utf-8') as f:
        whisperx_result = json.load(f)
    
    # ASS header
    ass_content = """[Script Info]
Title: WhisperX Karaoke Test
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,28,&Hffffff,&Hffffff,&H40000000,&H80000000,0,0,0,0,100,100,0,0,3,2,1,2,50,50,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    # Process only first 3 segments for testing
    for segment_idx, segment in enumerate(whisperx_result.get('segments', [])[:3]):
        words = segment.get('words', [])
        if not words:
            continue
            
        # Group words into lines (max 7 words per line)
        line_words = []
        line_start = None
        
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
            
            # Create lines based on word count
            should_break = (
                len(line_words) >= 7 or  # Max 7 words per line
                i == len(words) - 1  # Last word
            )
            
            if should_break and line_words:
                # Create karaoke line
                line_end = line_words[-1]['end']
                
                # Build karaoke text
                karaoke_text = ""
                
                for j, word_info in enumerate(line_words):
                    word = word_info['word']
                    word_start = word_info['start']
                    word_end = word_info['end']
                    
                    # Calculate timing
                    if j == 0:
                        # First word: delay from line start
                        delay_ms = int((word_start - line_start) * 100)
                        if delay_ms > 0:
                            karaoke_text += f"{{\\k{delay_ms}}}"
                    
                    # Duration for this word
                    word_duration_ms = int((word_end - word_start) * 100)
                    
                    # Add word with karaoke timing and highlighting
                    karaoke_text += f"{{\\c&H00ffff&\\k{word_duration_ms}}}{word}{{\\c&Hffffff&}}"
                    
                    if j < len(line_words) - 1:
                        karaoke_text += " "
                
                # Create dialogue event
                line_start_time = format_ass_time(line_start)
                line_end_time = format_ass_time(line_end)
                
                ass_content += f"Dialogue: 0,{line_start_time},{line_end_time},Default,,0,0,0,,{karaoke_text}\\n"
                
                # Reset for next line
                line_words = []
                line_start = None
    
    # Write test ASS file
    output_path = Path("/Users/sanjana/Desktop/Dont Listen Alone WhisperX/test_project/OUTPUT/the verdant whispers/karaoke_test.ass")
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(ass_content)
    
    print(f"Created karaoke test ASS file: {output_path}")
    
    # Also create a simple comparison file without karaoke
    simple_ass = ass_content.replace("[Events]", "[Events]").split("[Events]")[0] + """[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    # Add simple non-karaoke versions for comparison
    for segment_idx, segment in enumerate(whisperx_result.get('segments', [])[:3]):
        words = segment.get('words', [])
        if not words:
            continue
        
        start_time = format_ass_time(segment.get('start', 0))
        end_time = format_ass_time(segment.get('end', 0))
        text = segment.get('text', '').strip()
        
        simple_ass += f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{text}\\n"
    
    # Write simple comparison file
    simple_output_path = Path("/Users/sanjana/Desktop/Dont Listen Alone WhisperX/test_project/OUTPUT/the verdant whispers/simple_test.ass")
    with open(simple_output_path, 'w', encoding='utf-8') as f:
        f.write(simple_ass)
    
    print(f"Created simple comparison ASS file: {simple_output_path}")

if __name__ == "__main__":
    create_karaoke_ass_test()