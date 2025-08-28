#!/usr/bin/env python3
"""Simple script to upload the generated video to YouTube"""

import os
import sys
from pathlib import Path

# Add the src directory to Python path
current_dir = Path(__file__).parent
src_dir = current_dir / "src"
sys.path.insert(0, str(src_dir))

# Import using absolute path
sys.path.insert(0, str(src_dir))
from src.youtube_uploader import YouTubeUploader

def main():
    # Find the most recent video file
    output_dir = current_dir / "OUTPUT"
    video_files = list(output_dir.glob("*/bedtime_video_*.mp4"))
    
    if not video_files:
        print("❌ No video files found in OUTPUT directory")
        return
    
    # Get the most recent video file
    latest_video = max(video_files, key=lambda x: x.stat().st_mtime)
    print(f"📹 Found video: {latest_video}")
    
    # Get the story title from the directory name
    story_title = latest_video.parent.name
    print(f"📖 Story title: {story_title}")
    
    # Create video title and description
    video_title = f"The {story_title.title()}: A Chilling Bedtime Story"
    video_description = f"""A mysterious and unsettling story about {story_title}.

Subscribe for more chilling bedtime tales and horror stories.

#horrorstory #scarystories #creepy #nosleep #horror #chillingtales #bedtimestories"""
    
    # Initialize YouTube uploader
    uploader = YouTubeUploader()
    
    try:
        print("🚀 Starting YouTube upload...")
        print(f"📺 Title: {video_title}")
        print(f"📝 Description: {video_description[:100]}...")
        
        # Upload the video
        result = uploader.upload_video_with_thumbnail(
            video_file=str(latest_video),
            title=video_title,
            description=video_description,
            thumbnail_file=None  # No custom thumbnail for now
        )
        
        if result:
            print("✅ Upload successful!")
            print(f"🌐 Video URL: {result['video_url']}")
            if 'thumbnail_url' in result:
                print(f"🖼️ Thumbnail URL: {result['thumbnail_url']}")
        else:
            print("❌ Upload failed")
            
    except Exception as e:
        print(f"❌ Error during upload: {str(e)}")

if __name__ == "__main__":
    main()