#!/usr/bin/env python3
"""Script to schedule an existing video for upload to YouTube"""

import sys
import os
import logging
import argparse
import json
from pathlib import Path
from datetime import datetime

# Add the src directory to Python path
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("upload_existing_video.log")
    ]
)
logger = logging.getLogger(__name__)

# Import components
from src.youtube_uploader import YouTubeUploader
from src.schedule_utils import schedule_for_hong_kong_time
from src.config import OUTPUT_DIR

def find_latest_video(topic_dir=None):
    """Find the latest video file in the output directory
    
    Args:
        topic_dir: Optional specific topic directory to search in
        
    Returns:
        Tuple of (video_path, story_path, thumbnail_path) or (None, None, None) if not found
    """
    output_path = Path(OUTPUT_DIR)
    
    # If a specific topic directory is provided, look only there
    if topic_dir:
        topic_path = output_path / topic_dir
        if not topic_path.exists():
            logger.error(f"Topic directory not found: {topic_path}")
            return None, None, None
        
        search_dirs = [topic_path]
    else:
        # Otherwise, look in all topic directories
        search_dirs = [d for d in output_path.iterdir() if d.is_dir()]
        
    # Sort directories by modification time (newest first)
    search_dirs.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    for directory in search_dirs:
        # Find all MP4 files in this directory
        video_files = list(directory.glob("bedtime_video_*.mp4"))
        
        if not video_files:
            continue
            
        # Sort by modification time (newest first)
        video_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
        
        # Take the newest video file
        video_file = video_files[0]
        
        # Find the corresponding story JSON file
        timestamp = video_file.stem.split("_")[-1]  # Extract timestamp from filename
        story_files = list(directory.glob(f"bedtime_story_{timestamp}.json"))
        
        # Find the thumbnail file
        thumbnail_files = list(directory.glob("thumbnail_*.png"))
        thumbnail_file = thumbnail_files[0] if thumbnail_files else None
        
        if story_files:
            return video_file, story_files[0], thumbnail_file
        else:
            # Try to find any story file in the same directory
            story_files = list(directory.glob("bedtime_story_*.json"))
            if story_files:
                story_files.sort(key=lambda x: x.stat().st_mtime, reverse=True)
                return video_file, story_files[0], thumbnail_file
            else:
                return video_file, None, thumbnail_file
    
    return None, None, None

def upload_video(video_path, story_path, thumbnail_path=None, hour=6, minute=0, days_ahead=1):
    """Upload a video to YouTube with scheduling
    
    Args:
        video_path: Path to the video file
        story_path: Path to the story JSON file
        thumbnail_path: Path to the thumbnail file
        hour: Hour of day for scheduling (0-23, default: 6 for 6 AM HKT)
        minute: Minute of hour for scheduling (0-59, default: 0)
        days_ahead: Days ahead to schedule (default: 1 for tomorrow)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Load story data
        if story_path and story_path.exists():
            with open(story_path, 'r', encoding='utf-8') as f:
                story_data = json.load(f)
        else:
            logger.warning("Story JSON file not found. Using default metadata.")
            story_data = {
                "video_title": f"🌙 Don't Listen Alone: Sleep Story for Grown Ups 🌙 | {video_path.parent.name}",
                "video_description": "A relaxing bedtime story to help you drift off to sleep."
            }
        
        # Create YouTube uploader
        uploader = YouTubeUploader()
        
        # Calculate publish time
        publish_time, publish_iso = schedule_for_hong_kong_time(hour, minute, days_ahead)
        
        logger.info(f"📅 Scheduling video for {publish_time} ({publish_iso})")
        
        # Log thumbnail info
        if thumbnail_path:
            logger.info(f"🖼️ Using thumbnail: {thumbnail_path}")
        else:
            logger.warning("⚠️ No thumbnail found")
            
        # Upload the video with thumbnail
        result = uploader.upload_video_with_thumbnail(
            video_file=str(video_path),
            title=story_data.get("video_title", "Don't Listen Alone Sleep Story"),
            description=story_data.get("video_description", "A relaxing bedtime story"),
            thumbnail_file=str(thumbnail_path) if thumbnail_path else None,
            tags=["bedtime story", "sleep story", "relaxation", "dont listen alone"],
            category_id="22",  # People & Blogs
            privacy_status="private",
            publish_at=publish_iso
        )
        
        if result["success"]:
            logger.info(f"✅ Video scheduled successfully: {result['video_url']}")
            return True
        else:
            logger.error(f"❌ Failed to upload video: {result.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        logger.error(f"💥 Error uploading video: {str(e)}")
        return False

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Schedule an existing video for upload to YouTube')
    parser.add_argument('--topic', type=str, help='Specific topic directory to use')
    parser.add_argument('--hour', type=int, default=6, help='Hour of day for scheduling (0-23, default: 6)')
    parser.add_argument('--minute', type=int, default=0, help='Minute of hour for scheduling (0-59, default: 0)')
    parser.add_argument('--days', type=int, default=1, help='Days ahead to schedule (default: 1)')
    
    args = parser.parse_args()
    
    # Validate inputs
    if not (0 <= args.hour <= 23):
        logger.error(f"Invalid hour: {args.hour}. Must be between 0 and 23.")
        return 1
    
    if not (0 <= args.minute <= 59):
        logger.error(f"Invalid minute: {args.minute}. Must be between 0 and 59.")
        return 1
    
    if args.days < 0:
        logger.error(f"Invalid days ahead: {args.days}. Must be non-negative.")
        return 1
    
    # Find the latest video
    video_path, story_path, thumbnail_path = find_latest_video(args.topic)
    
    if not video_path:
        logger.error("❌ No video files found in the output directory.")
        return 1
    
    logger.info(f"🎬 Found video: {video_path}")
    if story_path:
        logger.info(f"📄 Found story data: {story_path}")
    if thumbnail_path:
        logger.info(f"🖼️ Found thumbnail: {thumbnail_path}")
    
    # Upload the video
    logger.info(f"🚀 Scheduling video for upload at {args.hour:02d}:{args.minute:02d} HKT, {args.days} day(s) ahead...")
    
    success = upload_video(video_path, story_path, thumbnail_path, args.hour, args.minute, args.days)
    
    if success:
        print("\n" + "="*60)
        print("🌟 VIDEO SCHEDULED SUCCESSFULLY! 🌟")
        print("="*60)
        print(f"🎬 Video: {video_path}")
        if thumbnail_path:
            print(f"🖼️ Thumbnail: {thumbnail_path}")
        print(f"📅 Scheduled for: {args.hour:02d}:{args.minute:02d} Hong Kong Time, {args.days} day(s) ahead")
        print("🌙 Sweet dreams! 🌙")
        return 0
    else:
        print("\n❌ Failed to schedule video upload")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
