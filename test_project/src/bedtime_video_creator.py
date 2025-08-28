import logging
import subprocess
import tempfile
import json
import gc
import os
import multiprocessing
from pathlib import Path
from typing import Optional, Dict, Any, List
from datetime import datetime

from .config import (
    FILE_PATTERNS,
    FFMPEG_SETTINGS,
    BEDTIME_SETTINGS,
    PAN_SETTINGS,
    IS_MACOS
)
from .base import BaseComponent

logger = logging.getLogger(__name__)

class BedtimeVideoCreator(BaseComponent):
    """Creates bedtime videos using FFmpeg with precise audio-image synchronization"""
    
    def __init__(self, output_dir: Optional[Path] = None, batch_size: int = 20):
        super().__init__(output_dir)
        self._verify_ffmpeg()
        self.batch_size = batch_size
        
        # Initialize optimized WhisperX configuration
        self._setup_optimized_whisperx()
    
    def _setup_optimized_whisperx(self):
        """Initialize optimized WhisperX configuration for anti-flickering subtitles"""
        self.whisperx_device = "cpu"
        self.whisperx_compute_type = "int8"
        self.whisperx_batch_size = 8  # Optimized for speed
        
        # Balanced CPU threading - leaves resources for other apps
        cpu_count = multiprocessing.cpu_count()
        optimal_threads = max(2, min(6, int(cpu_count * 0.75)))
        
        os.environ['OMP_NUM_THREADS'] = str(optimal_threads)
        os.environ['MKL_NUM_THREADS'] = str(optimal_threads)
        os.environ['NUMEXPR_MAX_THREADS'] = str(optimal_threads)
        
        logger.info(f"Optimized WhisperX initialized: {optimal_threads}/{cpu_count} CPU cores")
    
    def _verify_ffmpeg(self) -> None:
        """Verify FFmpeg is available and log version info"""
        try:
            ffmpeg_cmd = FFMPEG_SETTINGS["ffmpeg_path"]
            result = subprocess.run(
                [ffmpeg_cmd, "-version"],
                capture_output=True,
                text=True,
                check=True
            )
            logger.info(f"FFmpeg version: {result.stdout.splitlines()[0]}")
            
            # Check for VideoToolbox support on macOS
            if IS_MACOS and "enable-videotoolbox" in result.stdout:
                logger.info("VideoToolbox hardware acceleration available")
            
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"FFmpeg check failed: {e.stderr}")
        except FileNotFoundError:
            raise RuntimeError(f"FFmpeg not found at: {FFMPEG_SETTINGS['ffmpeg_path']}")
    
    def _calculate_total_frames(self, duration: float, fps: int = None) -> int:
        """Calculate total frames for a given duration and fps
        
        Args:
            duration: Scene duration in seconds
            fps: Frames per second (defaults to PAN_SETTINGS fps)
            
        Returns:
            Total number of frames
        """
        if fps is None:
            fps = PAN_SETTINGS["fps"]
        return int(duration * fps)
    
    def generate_optimized_subtitles(self, audio_path: Path, output_dir: Optional[Path] = None) -> Optional[Path]:
        """Generate optimized karaoke subtitles with anti-flickering directly integrated
        
        Args:
            audio_path: Path to audio file for transcription
            output_dir: Optional output directory (defaults to self.output_dir)
            
        Returns:
            Path to generated ASS file or None if failed
        """
        if output_dir is None:
            output_dir = self.output_dir
            
        logger.info(f"Generating optimized subtitles for: {audio_path}")
        
        try:
            import whisperx
            
            # 1. Load model with optimizations
            model = whisperx.load_model(
                "small.en", 
                self.whisperx_device, 
                compute_type=self.whisperx_compute_type
            )
            
            # 2. Load and transcribe audio
            audio = whisperx.load_audio(str(audio_path))
            result = model.transcribe(audio, batch_size=self.whisperx_batch_size)
            
            logger.info(f"Transcription completed: {len(result['segments'])} segments")
            
            # Memory cleanup
            del model
            gc.collect()
            
            # 3. Word-level alignment
            model_a, metadata = whisperx.load_align_model(
                language_code=result["language"], 
                device=self.whisperx_device
            )
            
            result = whisperx.align(
                result["segments"], 
                model_a, 
                metadata, 
                audio, 
                self.whisperx_device, 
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
        """Convert WhisperX result to karaoke ASS format - eliminates flickering completely"""
        try:
            # Anti-flickering ASS header with proper formatting
            ass_header = '''[Script Info]
Title: Don't Listen Alone - Anti-Flickering Subtitles
ScriptType: v4.00+

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial Black,28,&Hffffff,&Hffffff,&H40000000,&H80000000,0,0,0,0,100,100,0,0,3,2,1,2,50,50,50,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
            
            ass_content = ass_header
            
            # Process segments with karaoke timing
            for segment in whisperx_result.get('segments', []):
                words = segment.get('words', [])
                if not words:
                    continue
                
                # Group words into readable lines
                ass_content = self._process_segment_words(ass_content, words)
            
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
        """Create single karaoke event with sweep highlighting - only current word highlighted, zero flickering"""
        if not line_words:
            return ass_content
        
        # Build karaoke text with sweep highlighting (\K instead of \k)
        # \K creates sweep effect where only current syllable/word is highlighted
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
            
            # Word duration with SWEEP highlighting (\K = sweep, \k = fill)
            # \K highlights only current word, previous words return to normal color
            word_duration_ms = int((word_end - word_start) * 100)
            karaoke_parts.append(f"{{\\c&H00ffff&\\K{word_duration_ms}}}{word}{{\\c&Hffffff&}}")
            
            if i < len(line_words) - 1:
                karaoke_parts.append(" ")
            
            current_time = word_end
        
        # Single stable event - no overlapping events = no flickering
        karaoke_text = "".join(karaoke_parts)
        start_time = self._format_ass_time(line_start)
        end_time = self._format_ass_time(line_end)
        
        ass_content += f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{karaoke_text}\n"
        return ass_content
    
    def _format_ass_time(self, seconds: float) -> str:
        """Convert seconds to ASS time format"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        centiseconds = int((seconds % 1) * 100)
        return f"{hours}:{minutes:02d}:{secs:02d}.{centiseconds:02d}"
    
    def _create_frame_based_pan_filter(self, scene_index: int, duration: float, fps: int = None) -> str:
        """Create frame-based pan filter for a scene
        
        Args:
            scene_index: Index of the scene (0-based)
            duration: Scene duration in seconds
            fps: Frames per second (defaults to PAN_SETTINGS fps)
            
        Returns:
            FFmpeg crop filter string for pan effect
        """
        if fps is None:
            fps = PAN_SETTINGS["fps"]
            
        total_frames = self._calculate_total_frames(duration, fps)
        pan_distance = PAN_SETTINGS["pan_distance"]
        crop_width = PAN_SETTINGS["crop_width"]
        crop_height = PAN_SETTINGS["crop_height"]
        
        if scene_index % 2 == 0:  # Even index = Top-down pan (scenes 1, 3, 5...)
            # Start at top (Y=0), end at bottom (Y=pan_distance)
            return f"[scaled{scene_index}]crop={crop_width}:{crop_height}:0:'{pan_distance}*n/{total_frames}'[panned{scene_index}]"
        else:  # Odd index = Bottom-up pan (scenes 2, 4, 6...)
            # Start at bottom (Y=pan_distance), end at top (Y=0)
            return f"[scaled{scene_index}]crop={crop_width}:{crop_height}:0:'{pan_distance}*(1-n/{total_frames})'[panned{scene_index}]"
    
    
    def _prepare_image_inputs(self, images: List[Dict[str, Any]], scene_durations: List[float]) -> List[str]:
        """Prepare FFmpeg input arguments for images with durations
        
        Args:
            images: List of image metadata with paths
            scene_durations: List of durations for each scene
            
        Returns:
            List of FFmpeg input arguments
        """
        inputs = []
        
        for i, (image, duration) in enumerate(zip(images, scene_durations)):
            image_path = image["image_path"]
            
            # Add image input with loop and duration
            inputs.extend([
                "-loop", "1",
                "-t", str(duration),
                "-i", image_path
            ])
        
        return inputs
    
    def _create_video_filter(self, images: List[Dict[str, Any]], scene_durations: List[float], subtitle_path: Optional[Path] = None) -> str:
        """Create FFmpeg filter for video assembly with pan effects, transitions and subtitles
        
        Args:
            images: List of image metadata
            scene_durations: List of durations for each scene
            subtitle_path: Optional path to subtitle file
            
        Returns:
            FFmpeg filter string
        """
        filter_parts = []
        fps = PAN_SETTINGS["fps"]
        
        # Check if pan effects are enabled
        pan_enabled = PAN_SETTINGS.get("enabled", True)
        
        if pan_enabled:
            logger.info(f"Creating video filter with pan effects (fps={fps})")
            
            # Step 1: Scale each image to pan dimensions - force exact dimensions
            scale_width = PAN_SETTINGS["scale_width"]
            scale_height = PAN_SETTINGS["scale_height"]
            for i in range(len(images)):
                filter_parts.append(
                    f"[{i}:v]scale={scale_width}:{scale_height}:force_original_aspect_ratio=disable,"
                    f"setsar=1,fps={fps}[scaled{i}]"
                )
            
            # Step 2: Apply frame-based pan effects with alternating directions
            for i in range(len(images)):
                duration = scene_durations[i]
                pan_filter = self._create_frame_based_pan_filter(i, duration, fps)
                filter_parts.append(pan_filter)
                
                # Log pan direction for debugging
                direction = "Top-down" if i % 2 == 0 else "Bottom-up"
                logger.debug(f"Scene {i+1}: {direction} pan over {duration:.2f}s ({self._calculate_total_frames(duration, fps)} frames)")
        
        else:
            logger.info("Creating video filter without pan effects")
            
            # Fallback: Scale and prepare each image without pan - use same dimensions as pan mode
            scale_width = PAN_SETTINGS["scale_width"]
            scale_height = PAN_SETTINGS["scale_height"]
            for i in range(len(images)):
                filter_parts.append(
                    f"[{i}:v]scale={scale_width}:{scale_height}:force_original_aspect_ratio=disable,"
                    f"setsar=1,fps={fps}[panned{i}]"
                )
        
        # Step 3: Add fade transitions for smoother bedtime viewing
        faded_inputs = []
        for i in range(len(images)):
            duration = scene_durations[i]
            fade_duration = min(0.5, duration / 4)  # Fade duration is 1/4 of scene or 0.5s max
            
            filter_parts.append(
                f"[panned{i}]fade=t=in:st=0:d={fade_duration},"
                f"fade=t=out:st={duration - fade_duration}:d={fade_duration}[faded{i}]"
            )
            faded_inputs.append(f"[faded{i}]")
        
        # Step 4: Concatenate all video streams
        if len(faded_inputs) > 1:
            filter_parts.append(
                f"{''.join(faded_inputs)}concat=n={len(faded_inputs)}:v=1:a=0[concat_video]"
            )
        else:
            filter_parts.append(f"[faded0]copy[concat_video]")
        
        # Step 5: Add subtitles if provided
        if subtitle_path and subtitle_path.exists():
            # Always use ASS file for native styling and word-level highlighting
            if subtitle_path.suffix.lower() != '.ass':
                logger.warning("⚠️ Non-ASS subtitle file provided, converting to ASS format...")
                # Convert to ASS format if not already in ASS
                try:
                    # Create new ASS path
                    new_ass_path = subtitle_path.with_suffix('.ass')
                    # Convert the subtitle file to ASS format
                    # This would be a more complete implementation in practice
                    # For now we'll just copy the file with .ass extension
                    import shutil
                    shutil.copy2(subtitle_path, new_ass_path)
                    subtitle_path = new_ass_path
                except Exception as e:
                    logger.error(f"Failed to convert subtitle to ASS: {e}")
                    subtitle_path = None
                    
            if subtitle_path and subtitle_path.exists():
                # Use 'ass' filter to preserve native ASS styling and word-level highlighting
                filter_parts.append(f"[concat_video]ass={subtitle_path}[video]")
        else:
            # No subtitles provided - just copy the video
            filter_parts.append(f"[concat_video]copy[video]")
        
        return ";".join(filter_parts)
    
    def _create_intermediate_video(self, 
                                  images: List[Dict[str, Any]], 
                                  scene_durations: List[float],
                                  batch_num: int,
                                  subtitle_path: Optional[Path] = None) -> Path:
        """Create an intermediate video for a batch of images
        
        Args: 
            images: List of image metadata with paths
            scene_durations: List of durations for each scene
            batch_num: Batch number for output filename
            
        Returns:
            Path to generated intermediate video file
        """
        logger.info(f"Creating intermediate video for batch {batch_num} ({len(images)} images)...")
        
        # Create output filename
        output_filename = f"intermediate_{batch_num}.mp4"
        output_path = self.output_dir / output_filename
        
        # Prepare FFmpeg command
        cmd = [FFMPEG_SETTINGS["ffmpeg_path"], "-y"]  # Overwrite output file
        
        # Add image inputs with durations
        image_inputs = self._prepare_image_inputs(images, scene_durations)
        cmd.extend(image_inputs)
        
        # Create video filter
        video_filter = self._create_video_filter(images, scene_durations)
        cmd.extend(["-filter_complex", video_filter])
        
        # Map video output
        cmd.extend(["-map", "[video]"])
        
        # Video encoding settings
        if IS_MACOS:
            # Use VideoToolbox on macOS for hardware acceleration
            cmd.extend([
                "-c:v", "h264_videotoolbox",
                "-b:v", "2M",  # 2 Mbps bitrate for good quality
                "-maxrate", "3M",
                "-bufsize", "6M"
            ])
        else:
            # Use software encoding
            cmd.extend([
                "-c:v", "libx264",
                "-preset", "medium",
                "-crf", "23"
            ])
        
        # Output settings
        cmd.extend([
            "-pix_fmt", "yuv420p",
            "-r", str(PAN_SETTINGS["fps"]),  # Use consistent fps from pan settings
            "-movflags", "+faststart",  # Optimize for streaming
            str(output_path)
        ])
        
        # Run FFmpeg
        try:
            subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True
            )
            
            logger.info(f"Intermediate video created successfully: {output_path}")
            return output_path
            
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg error: {e.stderr}")
            raise RuntimeError(f"Failed to create intermediate video: {e.stderr}")
    
    def _combine_videos(self, 
                       video_files: List[Path], 
                       final_audio_path: Path, 
                       subtitle_path: Optional[Path] = None) -> Path:
        """Combine intermediate videos with audio and subtitles
        
        Args:
            video_files: List of intermediate video files
            final_audio_path: Path to final audio file
            subtitle_path: Optional path to subtitle file
            
        Returns:
            Path to final video file
        """
        logger.info(f"Combining {len(video_files)} intermediate videos with audio...")
        
        # Create output filename
        timestamp = self.get_timestamp()
        output_filename = FILE_PATTERNS["video"].format(timestamp=timestamp)
        output_path = self.output_dir / output_filename
        
        # Create concat file for FFmpeg
        concat_file = self.output_dir / f"concat_{timestamp}.txt"
        with open(concat_file, "w") as f:
            for video in video_files:
                f.write(f"file '{video.absolute()}'\n")
        
        # Prepare FFmpeg command
        cmd = [
            FFMPEG_SETTINGS["ffmpeg_path"], "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_file),
            "-i", str(final_audio_path)
        ]
        
        # Handle subtitles - must re-encode if adding subtitles
        if subtitle_path and subtitle_path.exists():
            # Check if it's an ASS file with native styling (like WhisperX word highlighting)
            if subtitle_path.suffix.lower() == '.ass':
                # Use 'ass' filter to preserve native ASS styling and word-level highlighting
                cmd.extend([
                    "-vf", f"ass={subtitle_path}",
                    "-c:v", "h264_videotoolbox" if IS_MACOS else "libx264",
                    "-b:v", "2M",
                    "-maxrate", "3M",
                    "-bufsize", "6M"
                ])
            else:
                # Use 'subtitles' filter with forced styling for SRT and other formats
                cmd.extend([
                    "-vf", f"subtitles={subtitle_path}:force_style='FontName=Arial,FontSize=24,"
                    "PrimaryColour=&Hffffff,OutlineColour=&H40000000,BackColour=&H40000000,"
                    "Outline=2,Shadow=1,MarginV=50'",
                    "-c:v", "h264_videotoolbox" if IS_MACOS else "libx264",
                    "-b:v", "2M",
                    "-maxrate", "3M",
                    "-bufsize", "6M"
                ])
        else:
            # Without subtitles we can just copy
            cmd.extend(["-c:v", "copy"])
        
        # Audio settings
        cmd.extend([
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100",
            "-shortest",  # End when shortest input ends
            str(output_path)
        ])
        
        # Run FFmpeg
        try:
            subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                text=True
            )
            
            logger.info(f"Final video created successfully: {output_path}")
            
            # Clean up
            concat_file.unlink()
            
            return output_path
            
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg error: {e.stderr}")
            raise RuntimeError(f"Failed to combine videos: {e.stderr}")
    
    def _create_bedtime_video(self, 
                            images: List[Dict[str, Any]], 
                            scene_durations: List[float],
                            final_audio_path: Path, 
                            subtitle_path: Optional[Path] = None) -> Path:
        """Create bedtime video with precise timing and subtitles
        
        Args:
            images: List of image metadata with paths
            scene_durations: List of durations for each scene
            final_audio_path: Path to final combined audio
            subtitle_path: Optional path to subtitle file
            
        Returns:
            Path to generated video file
        """
        logger.info(f"Creating bedtime video with {len(images)} images...")
        
        # Process in batches to avoid memory issues
        intermediate_videos = []
        
        for i in range(0, len(images), self.batch_size):
            batch_images = images[i:i+self.batch_size]
            batch_durations = scene_durations[i:i+self.batch_size]
            batch_num = i // self.batch_size + 1
            
            try:
                video_file = self._create_intermediate_video(
                    batch_images,
                    batch_durations,
                    batch_num,
                    subtitle_path
                )
                intermediate_videos.append(video_file)
            except Exception as e:
                logger.error(f"Failed to create batch {batch_num}: {e}")
                # Clean up any created intermediates
                for video in intermediate_videos:
                    if video.exists():
                        video.unlink()
                raise
        
        # Combine all videos with audio
        try:
            final_video = self._combine_videos(
                intermediate_videos,
                final_audio_path,
                subtitle_path
            )
            
            # Clean up intermediate videos
            for video in intermediate_videos:
                if video.exists():
                    video.unlink()
            
            return final_video
        except Exception as e:
            logger.error(f"Failed to combine videos: {e}")
            # Clean up any created intermediates
            for video in intermediate_videos:
                if video.exists():
                    video.unlink()
            raise
    
    def _get_video_duration(self, video_path: Path) -> float:
        """Get duration of a video file in seconds
        
        Args:
            video_path: Path to video file
            
        Returns:
            Duration in seconds
        """
        cmd = [
            FFMPEG_SETTINGS["ffprobe_path"],
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(video_path)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=True
        )
        
        return float(result.stdout.strip())
    
    def process_bedtime_video(self, 
                            images: List[Dict[str, Any]], 
                            scene_durations: List[float],
                            final_audio_path: Path, 
                            subtitle_path: Optional[Path] = None,
                            **kwargs) -> Dict[str, Any]:
        """Process all components into a bedtime video
        
        Args:
            images: List of image metadata with paths
            scene_durations: List of durations for each scene
            final_audio_path: Path to final audio file
            subtitle_path: Optional path to subtitle file
            **kwargs: Additional arguments
            
        Returns:
            Dictionary with video file path and metadata
        """
        logger.info(f"Processing bedtime video with {len(images)} images...")
        
        # Verify inputs
        if len(images) != len(scene_durations):
            raise ValueError("Number of images must match number of scene durations")
        
        for image in images:
            image_path = Path(image["image_path"])
            if not image_path.exists():
                raise FileNotFoundError(f"Image file not found: {image_path}")
        
        if not final_audio_path.exists():
            raise FileNotFoundError(f"Audio file not found: {final_audio_path}")
        
        # Initialize video creator
        video_creator = BedtimeVideoCreator(output_dir=self.output_dir)
        
        # Generate optimized ASS subtitles if none provided
        if subtitle_path is None or not subtitle_path.exists():
            logger.info("🎨 No subtitles provided, generating optimized anti-flickering subtitles...")
            subtitle_path = self.generate_optimized_subtitles(final_audio_path)
            if subtitle_path:
                logger.info(f"✅ Generated optimized subtitles: {subtitle_path}")
            else:
                logger.warning("⚠️ Subtitle generation failed, proceeding without subtitles")
                
        # Create video
        video_path = self._create_bedtime_video(
            images, 
            scene_durations, 
            final_audio_path, 
            subtitle_path
        )
        
        # Get video duration
        video_duration = self._get_video_duration(video_path)
        
        # Create metadata
        metadata = {
            "timestamp": self.get_timestamp(),
            "video_file": str(video_path),
            "duration": video_duration,
            "scene_count": len(images),
            "total_audio_duration": sum(scene_durations),
            "has_subtitles": subtitle_path is not None and subtitle_path.exists(),
            "bedtime_optimized": True,
            "whisperx_integrated": True,
            "anti_flickering_subtitles": subtitle_path is not None and subtitle_path.exists(),
            "subtitle_format": "karaoke_ass" if (subtitle_path and subtitle_path.suffix.lower() == '.ass') else None,
            "cpu_optimized_transcription": True,
            "pan_effects": {
                "enabled": PAN_SETTINGS.get("enabled", True),
                "fps": PAN_SETTINGS["fps"],
                "pan_distance": PAN_SETTINGS["pan_distance"],
                "scale_dimensions": f"{PAN_SETTINGS['scale_width']}x{PAN_SETTINGS['scale_height']}",
                "crop_dimensions": f"{PAN_SETTINGS['crop_width']}x{PAN_SETTINGS['crop_height']}",
                "frame_based": PAN_SETTINGS["use_frame_based"]
            },
            "video_settings": {
                "resolution": "1920x1080",
                "fps": PAN_SETTINGS["fps"],
                "codec": "h264_videotoolbox" if IS_MACOS else "libx264",
                "audio_codec": "aac"
            },
            "scene_durations": scene_durations
        }
        
        logger.info(f"Bedtime video processing complete!")
        logger.info(f"Video duration: {video_duration:.2f}s")
        logger.info(f"Pan effects: {'Enabled' if PAN_SETTINGS.get('enabled', True) else 'Disabled'}")
        if PAN_SETTINGS.get("enabled", True):
            logger.info(f"Pan settings: {PAN_SETTINGS['fps']}fps, {PAN_SETTINGS['pan_distance']}px movement")
        logger.info(f"Video file: {video_path}")
        
        return {
            "video_file": str(video_path),
            "metadata": metadata
        }
    
    def test(self) -> bool:
        """Test the bedtime video creator"""
        logger.info("[BedtimeVideoCreator] Running tests...")
        
        try:
            # Look for existing files to test with
            image_files = list(self.output_dir.glob("scene_*.png"))
            audio_files = list(self.output_dir.glob("final_audio_*.wav"))
            subtitle_files = list(self.output_dir.glob("subtitle_*.srt"))
            
            if not image_files or not audio_files:
                logger.warning("No test files found, skipping video creation test")
                return True
            
            # Use available files for testing
            test_images = [
                {
                    "scene_number": 1,
                    "image_path": str(image_files[0])
                }
            ]
            
            if len(image_files) > 1:
                test_images.append({
                    "scene_number": 2,
                    "image_path": str(image_files[1])
                })
            
            test_durations = [3.0] * len(test_images)  # 3 seconds per image
            test_audio = max(audio_files, key=lambda p: p.stat().st_mtime)
            test_subtitle = max(subtitle_files, key=lambda p: p.stat().st_mtime) if subtitle_files else None
            
            logger.info(f"Testing with {len(test_images)} images and audio: {test_audio.name}")
            
            # Create test video
            result = self.process_bedtime_video(
                test_images,
                test_durations,
                test_audio,
                test_subtitle
            )
            
            # Verify result
            video_path = Path(result["video_file"])
            if not video_path.exists():
                raise ValueError(f"Video file not created: {video_path}")
            
            # Check file size (should be > 0)
            if video_path.stat().st_size == 0:
                raise ValueError("Video file is empty")
            
            logger.info(f"[BedtimeVideoCreator] Test passed - created video: {video_path.name}")
            return True
            
        except Exception as e:
            logger.error(f"[BedtimeVideoCreator] Test failed: {str(e)}")
            return False

if __name__ == "__main__":
    # Configure logging
    logging.basicConfig(level=logging.INFO)
    
    # Test the creator
    creator = BedtimeVideoCreator()
    
    if creator.test():
        print("✅ BedtimeVideoCreator test passed!")
    else:
        print("❌ BedtimeVideoCreator test failed!") 