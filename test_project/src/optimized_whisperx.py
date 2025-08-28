#!/usr/bin/env python3
"""
Optimized WhisperX Integration with Karaoke Subtitles
Anti-flickering solution for Don't Listen Alone WhisperX project
"""

import json
import logging
import gc
import os
import multiprocessing
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

class OptimizedWhisperX:
    """CPU-optimized WhisperX with karaoke subtitle generation"""
    
    def __init__(self):
        """Initialize with balanced CPU optimization"""
        self.device = "cpu"
        self.compute_type = "int8"
        self.batch_size = 8  # Optimized for speed
        
        # Balanced CPU threading - leaves resources for other apps
        cpu_count = multiprocessing.cpu_count()
        optimal_threads = max(2, min(6, int(cpu_count * 0.75)))
        
        os.environ['OMP_NUM_THREADS'] = str(optimal_threads)
        os.environ['MKL_NUM_THREADS'] = str(optimal_threads)
        os.environ['NUMEXPR_MAX_THREADS'] = str(optimal_threads)
        
        logger.info(f"Optimized WhisperX initialized: {optimal_threads}/{cpu_count} CPU cores")
    
    def generate_subtitles(self, audio_path: Path, output_dir: Path) -> Optional[Path]:
        """Generate optimized karaoke subtitles with anti-flickering"""
        logger.info(f"Generating optimized subtitles: {audio_path}")
        
        try:
            import whisperx
            
            # 1. Load model with optimizations
            model = whisperx.load_model("small.en", self.device, compute_type=self.compute_type)
            
            # 2. Load and transcribe audio
            audio = whisperx.load_audio(str(audio_path))
            result = model.transcribe(audio, batch_size=self.batch_size)
            
            logger.info(f"Transcription completed: {len(result['segments'])} segments")
            
            # Memory cleanup
            del model
            gc.collect()
            
            # 3. Word-level alignment
            model_a, metadata = whisperx.load_align_model(
                language_code=result["language"], 
                device=self.device
            )
            
            result = whisperx.align(
                result["segments"], 
                model_a, 
                metadata, 
                audio, 
                self.device, 
                return_char_alignments=False
            )
            
            logger.info("Word-level alignment completed")
            
            # Memory cleanup
            del model_a, audio
            gc.collect()
            
            # 4. Save JSON and generate optimized ASS
            json_path = output_dir / f"{audio_path.stem}.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            # 5. Generate anti-flickering karaoke ASS
            ass_path = output_dir / f"{audio_path.stem}.ass"
            if self._convert_to_karaoke_ass(result, ass_path):
                logger.info(f"Generated anti-flickering ASS: {ass_path}")
                return ass_path
            
            return None
            
        except Exception as e:
            logger.error(f"WhisperX processing failed: {e}")
            return None
    
    def _convert_to_karaoke_ass(self, whisperx_result: dict, output_path: Path) -> bool:
        """Convert to karaoke ASS format - eliminates flickering completely"""
        try:
            # Anti-flickering ASS header
            ass_content = """[Script Info]
Title: Don't Listen Alone - Anti-Flickering Subtitles
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,28,&Hffffff,&Hffffff,&H40000000,&H80000000,0,0,0,0,100,100,0,0,3,2,1,2,50,50,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
            
            # Process segments with karaoke timing
            for segment in whisperx_result.get('segments', []):
                words = segment.get('words', [])
                if not words:
                    continue
                
                # Group words into readable lines
                self._process_segment_words(ass_content, words)
            
            # Write optimized ASS file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(ass_content)
            
            return True
            
        except Exception as e:
            logger.error(f"ASS conversion failed: {e}")
            return False
    
    def _process_segment_words(self, ass_content: str, words: list) -> str:
        """Process words into karaoke lines with anti-flickering"""
        line_words = []
        line_start = None
        
        for i, word_data in enumerate(words):
            word = word_data.get('word', '').strip()
            start = word_data.get('start', 0)
            end = word_data.get('end', 0)
            
            if line_start is None:
                line_start = start
            
            line_words.append({'word': word, 'start': start, 'end': end})
            
            # Create lines (max 7 words for readability)
            should_break = (
                len(line_words) >= 7 or
                (i < len(words) - 1 and words[i + 1].get('start', 0) - end > 1.0) or
                i == len(words) - 1
            )
            
            if should_break and line_words:
                line_end = line_words[-1]['end']
                ass_content = self._create_karaoke_line(ass_content, line_words, line_start, line_end)
                line_words = []
                line_start = None
        
        return ass_content
    
    def _create_karaoke_line(self, ass_content: str, line_words: list, line_start: float, line_end: float) -> str:
        """Create single karaoke event - zero flickering"""
        if not line_words:
            return ass_content
        
        # Build karaoke text with optimized timing
        karaoke_parts = []
        current_time = line_start
        
        for i, word_info in enumerate(line_words):
            word = word_info['word']
            word_start = word_info['start']
            word_end = word_info['end']
            
            # Add delay if needed
            if word_start > current_time:
                delay_ms = int((word_start - current_time) * 100)
                if delay_ms > 0:
                    karaoke_parts.append(f"{{\\k{delay_ms}}}")
            
            # Word duration and highlighting
            word_duration_ms = int((word_end - word_start) * 100)
            karaoke_parts.append(f"{{\\c&H00ffff&\\k{word_duration_ms}}}{word}{{\\c&Hffffff&}}")
            
            if i < len(line_words) - 1:
                karaoke_parts.append(" ")
            
            current_time = word_end
        
        # Single stable event
        karaoke_text = "".join(karaoke_parts)
        start_time = self._format_ass_time(line_start)
        end_time = self._format_ass_time(line_end)
        
        ass_content += f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{karaoke_text}\\n"
        return ass_content
    
    def _format_ass_time(self, seconds: float) -> str:
        """Convert seconds to ASS time format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centiseconds = int((seconds % 1) * 100)
        return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"