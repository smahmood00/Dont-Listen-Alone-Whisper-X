"""Main pipeline for automated bedtime history video creation"""

import logging
import json
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
import sys
from os.path import dirname, abspath
import pytz # Added for timezone handling

# Add the project root to Python path
project_root = dirname(dirname(abspath(__file__)))
sys.path.append(project_root)

# Import components using absolute imports
from src.topic_generator import TopicGenerator
from src.new_ancient_history_story_generator import NewAncientHistoryStoryGenerator
from src.bedtime_image_generator import BedtimeImageGenerator
from src.scene_audio_generator import SceneAudioGenerator
# from src.subtitle_generator import SubtitleGenerator  # Now using integrated WhisperX
from src.bedtime_video_creator import BedtimeVideoCreator
from src.youtube_uploader import YouTubeUploader
# from src.thumbnail_generator import ThumbnailGenerator
from src.config import OUTPUT_DIR, FILE_PATTERNS, YOUTUBE_SETTINGS
from src.utils import file_manager
from src.schedule_utils import schedule_for_hong_kong_time, format_schedule_info

logger = logging.getLogger(__name__)

class BedtimeHistoryPipeline:
    """Main pipeline for bedtime history video creation"""
    
    def __init__(self, prompt_name: Optional[str] = None):
        """Initialize pipeline components
        
        Args:
            prompt_name: Optional name of the prompt being processed
        """
        self.prompt_name = prompt_name or "default"
        self.output_dir = Path(OUTPUT_DIR) / self.prompt_name
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Define the absolute path for covered_prompts.json
        # This ensures the TopicGenerator always looks in the correct 'src' directory.
        covered_prompts_file_path = Path(__file__).parent / "covered_prompts.json"

        # Initialize components with new generators
        self.topic_generator = TopicGenerator(covered_prompts_path=covered_prompts_file_path)
        self.story_generator = NewAncientHistoryStoryGenerator(output_dir=self.output_dir)  # Use new story generator
        # self.thumbnail_generator = ThumbnailGenerator(output_dir=self.output_dir)
        self.image_generator = BedtimeImageGenerator(output_dir=self.output_dir)
        self.audio_generator = SceneAudioGenerator(output_dir=self.output_dir)
        # Subtitle generation now integrated into BedtimeVideoCreator with anti-flickering WhisperX
        self.video_creator = BedtimeVideoCreator(output_dir=self.output_dir)
        self.youtube_uploader = YouTubeUploader()  # No output_dir needed for YouTube uploader
        
        logger.info(f"All pipeline components initialized successfully in {self.output_dir}!")

    def run(self, prompt: Optional[str] = None, schedule_publish: Optional[datetime] = None) -> Dict[str, Any]:
        """Run the complete pipeline
        
        Args:
            prompt: Optional user prompt for story generation. If None, generates a new topic.
            schedule_publish: Optional datetime for when to publish the video (for scheduling)
            
        Returns:
            Dictionary with pipeline results and metadata
        """
        try:
            logger.info("🌙 Starting Bedtime History Video Creation Pipeline...")
            logger.info("=" * 60)

            # Step 1: Generate topic if no prompt provided
            if not prompt:
                logger.info("🎯 Step 1a: Generating new topic...")
                topic_result = self.topic_generator.generate_mystery_prompt()
                
                if not topic_result["success"]:
                    raise RuntimeError(f"Topic generation failed: {topic_result.get('error', 'Unknown error')}")
                
                self.prompt_name = topic_result["topic"]
                prompt = topic_result["prompt"]
                logger.info(f"✅ Generated topic: {self.prompt_name}")
                
                # Update output directory for new topic
                self.output_dir = Path(OUTPUT_DIR) / self.prompt_name
                self.output_dir.mkdir(parents=True, exist_ok=True)
                
                # Update output directories for all components
                for component in [self.story_generator, 
                                # self.thumbnail_generator, 
                                self.image_generator, self.audio_generator, 
                                self.video_creator]:
                    if hasattr(component, 'output_dir'):
                        component.output_dir = self.output_dir
            
            logger.info(f"📖 Using prompt: {prompt[:100]}...")
            
            # Step 2: Generate bedtime story
            logger.info("🎭 Step 2: Generating bedtime story...")
            story_result = self.story_generator.process(prompt)
            
            if not story_result or "story_data" not in story_result:
                raise RuntimeError("Story generation failed")
            
            story_data = story_result["story_data"]
            metadata = story_result["metadata"]
            
            logger.info(f"✅ Generated story with {metadata['statistics']['scene_count']} scenes")
            logger.info(f"📊 Story stats: {metadata['statistics']['total_words']} words")
            
            # Step 3: Generate thumbnail for YouTube (COMMENTED OUT)
            # logger.info("🖼️ Step 3: Generating YouTube thumbnail...")
            # thumbnail_result = self.thumbnail_generator.process(story_result)
            # 
            # if not thumbnail_result or not thumbnail_result.get("success", False):
            #     logger.warning("Thumbnail generation failed, proceeding without custom thumbnail")
            #     thumbnail_file = None
            # else:
            #     thumbnail_file = thumbnail_result["thumbnail_file"]
            #     logger.info(f"✅ Generated YouTube thumbnail: {thumbnail_file}")
            
            # Set thumbnail_file to None since we're not generating thumbnails
            thumbnail_file = None
            
            # Step 4: Generate scene images
            logger.info("🎨 Step 4: Generating scene images...")
            image_result = self.image_generator.process_scenes(story_data["scenes"])
            
            if not image_result:
                raise RuntimeError("Image generation failed")
                
            logger.info(f"✅ Generated {len(image_result['images'])} scene images")
            
            # Step 5: Generate scene audio
            logger.info("🎵 Step 5: Generating scene audio...")
            audio_result = self.audio_generator.process_scenes(story_data["scenes"])
            
            if not audio_result or "combined_audio" not in audio_result:
                raise RuntimeError("Audio generation failed")
                
            logger.info(f"✅ Generated {len(audio_result['scene_audios'])} scene audio files")
            logger.info(f"📊 Total audio duration: {audio_result['metadata']['total_duration']:.2f}s")
            
            # Step 6: Create final video with integrated anti-flickering subtitles
            # BedtimeVideoCreator now automatically generates optimized WhisperX subtitles!
            logger.info("🎬 Step 6: Creating final video with integrated anti-flickering subtitles...")
            
            # Ensure we have a valid subtitle path
            subtitle_path = None
            if "subtitle_path" in audio_result:
                subtitle_path = Path(audio_result["subtitle_path"])
                if not subtitle_path.exists():
                    subtitle_path = None
            
            # Create video with proper subtitle integration
            video_result = self.video_creator.process_bedtime_video(
                images=image_result["images"],
                scene_durations=[audio["duration"] for audio in audio_result["scene_audios"]],
                final_audio_path=Path(audio_result["combined_audio"]["final_audio_file"]),
                subtitle_path=subtitle_path
            )
            
            if not video_result or "metadata" not in video_result:
                raise RuntimeError("Video creation failed")
                
            logger.info(f"✅ Created video with integrated subtitles: {video_result['video_file']}")
            logger.info(f"📊 Video duration: {video_result['metadata']['duration']:.2f}s")
            logger.info(f"🎯 Anti-flickering subtitles: {video_result['metadata'].get('anti_flickering_subtitles', 'Generated')}") 
            
            # Step 7: Upload to YouTube with thumbnail
            logger.info("📺 Step 7: Uploading to YouTube...")
            
            # Prepare upload parameters
            upload_params = {
                "video_file": video_result["video_file"],
                "title": story_data["video_title"],
                "description": story_data["video_description"],
                "thumbnail_file": thumbnail_file
            }
            
            # Add scheduling if specified, otherwise use Hong Kong time default
            if schedule_publish:
                # Make sure we're using the ISO string format, not the datetime object
                if hasattr(schedule_publish, 'isoformat'):
                    # Convert to UTC and format properly for YouTube API
                    publish_at = schedule_publish.astimezone(pytz.UTC).strftime('%Y-%m-%dT%H:%M:%S.%fZ')
                else:
                    # Already a string
                    publish_at = schedule_publish
                upload_params["publish_at"] = publish_at
                logger.info(f"📅 Scheduling video for publication at: {publish_at}")
            elif YOUTUBE_SETTINGS.get("schedule_settings", {}).get("enabled", False):
                # Use Eastern Standard Time scheduling
                schedule_config = YOUTUBE_SETTINGS["schedule_settings"]
                hour = schedule_config.get("hour", 18)  # Default to 6 PM
                minute = schedule_config.get("minute", 0)
                days_ahead = schedule_config.get("days_ahead", 1)
                
                publish_time, publish_iso = schedule_for_hong_kong_time(hour, minute, days_ahead)
                upload_params["publish_at"] = publish_iso
                upload_params["privacy_status"] = "private"  # Must be private for scheduled videos
                
                logger.info("📅 Using Eastern Standard Time scheduling (6 PM EST)")
                logger.info(format_schedule_info(publish_time))
            
            upload_result = self.youtube_uploader.upload_video_with_thumbnail(**upload_params)
            
            if not upload_result:
                raise RuntimeError("YouTube upload failed")
                
            logger.info(f"✅ Uploaded video: {upload_result['video_url']}")
            if "thumbnail_url" in upload_result:
                logger.info(f"✅ Set custom thumbnail: {upload_result['thumbnail_url']}")
            
            # Save pipeline metadata
            metadata = {
                "timestamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
                "prompt": prompt,
                "story": story_result,
                "thumbnail": {"success": False, "error": "Thumbnail generation disabled"},
                "images": image_result,
                "audio": audio_result,
                "subtitles": {"success": True, "method": "integrated_whisperx", "anti_flickering": True},
                "video": video_result,
                "youtube": upload_result
            }
            
            metadata_file = self.output_dir / FILE_PATTERNS["pipeline_metadata"].format(
                timestamp=datetime.now().strftime("%Y%m%d_%H%M%S")
            )
            
            with open(metadata_file, "w") as f:
                json.dump(metadata, f, indent=2)
            
            logger.info("✨ Bedtime video creation successful!")
            
            return {
                "success": True,
                "video_file": video_result["video_file"],
                "youtube_url": upload_result["video_url"],
                "thumbnail_file": thumbnail_file,
                "metadata": metadata
            }
            
        except Exception as e:
            logger.error(f"❌ Pipeline failed: {str(e)}")
            logger.error("💔 Bedtime video creation unsuccessful")
            
            # Save error metadata
            error_metadata = {
                "timestamp": datetime.now().strftime("%Y%m%d_%H%M%S"),
                "prompt": prompt,
                "error": str(e)
            }
            
            error_file = self.output_dir / FILE_PATTERNS["pipeline_metadata_error"].format(
                timestamp=datetime.now().strftime("%Y%m%d_%H%M%S")
            )
            
            with open(error_file, "w") as f:
                json.dump(error_metadata, f, indent=2)
                
            logger.info(f"Pipeline metadata saved to: {error_file}")
            
            return {
                "success": False,
                "error": str(e),
                "metadata": error_metadata
            }
    
    def test_all_components(self) -> bool:
        """Test all pipeline components
        
        Returns:
            True if all tests pass, False otherwise
        """
        logger.info("🧪 Testing all bedtime history pipeline components...")
        
        components = [
            ("Topic Generator", self.topic_generator),
            ("Story Generator", self.story_generator),
            # ("Thumbnail Generator", self.thumbnail_generator),
            ("Image Generator", self.image_generator),
            ("Audio Generator", self.audio_generator),
            ("Video Creator (with Integrated WhisperX)", self.video_creator),
            ("YouTube Uploader", self.youtube_uploader)
        ]
        
        all_passed = True
        for name, component in components:
            try:
                logger.info(f"Testing {name}...")
                if component.test():
                    logger.info(f"✅ {name} test passed")
                else:
                    logger.error(f"❌ {name} test failed")
                    all_passed = False
            except Exception as e:
                logger.error(f"❌ {name} test error: {str(e)}")
                all_passed = False
        
        if all_passed:
            logger.info("🎉 All component tests passed!")
        else:
            logger.error("💔 Some component tests failed")
        
        return all_passed
    
    def cleanup(self) -> None:
        """Cleanup any resources"""
        logger.info("🧹 Cleaning up pipeline resources...")
        for component in [self.topic_generator, self.story_generator, # self.thumbnail_generator, 
                         self.image_generator, self.audio_generator, self.video_creator, self.youtube_uploader]:
            if hasattr(component, 'cleanup'):
                component.cleanup()

def find_next_prompt(prompts_dir: Path, progress_file: Path) -> Optional[Path]:
    """Find the next prompt file that hasn't been processed."""
    if not progress_file.exists():
        processed_prompts = set()
    else:
        with open(progress_file, 'r', encoding='utf-8') as f:
            processed_prompts = {line.strip() for line in f if line.strip()}
            
    for prompt_file in sorted(prompts_dir.glob("*.txt")):
        if prompt_file.stem not in processed_prompts:
            return prompt_file
    return None

def mark_prompt_as_processed(prompt_name: str, progress_file: Path):
    """Mark a prompt as processed by adding it to the progress file."""
    with open(progress_file, 'a', encoding='utf-8') as f:
        f.write(f"{prompt_name}\n")

if __name__ == "__main__":
    # Configure logging for better output
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler("bedtime_pipeline.log")
        ]
    )
    
    logger.info("🚀 Starting direct pipeline run...")
    
    project_root = Path(__file__).parent.parent
    prompts_dir = project_root / "prompts"
    progress_file = project_root / "prompt_progress.txt"
    
    # Create pipeline with no initial prompt name
    pipeline = BedtimeHistoryPipeline()
    
    try:
        # Run the pipeline without a prompt to trigger topic generation
        logger.info("🎯 Starting pipeline with automatic topic generation...")
        result = pipeline.run()
        
        if result["success"]:
            print("\n" + "="*60)
            print("🌟 BEDTIME HISTORY VIDEO CREATED SUCCESSFULLY! 🌟")
            print("="*60)
            print(f"🎯 Topic: {pipeline.prompt_name}")
            print(f"📺 Video: {result['video_file']}")
            print(f"🌐 YouTube: {result['youtube_url']}")
            if "thumbnail_file" in result and result["thumbnail_file"]:
                print(f"🖼️ Thumbnail: {result['thumbnail_file']}")
            print(f"📊 Duration: {result['metadata']['video']['metadata']['duration']:.2f}s")
            print(f"🎬 Scenes: {len(result['metadata']['story']['story_data']['scenes'])}")
            print("🌙 Sweet dreams! 🌙")
            
            # Mark the generated topic as processed
            mark_prompt_as_processed(pipeline.prompt_name, progress_file)
        else:
            print(f"\n❌ Pipeline failed: {result['error']}")
            
    except KeyboardInterrupt:
        logger.info("🛑 Pipeline interrupted by user")
    except Exception as e:
        logger.error(f"💥 Unexpected error: {str(e)}")
    finally:
        pipeline.cleanup()
 