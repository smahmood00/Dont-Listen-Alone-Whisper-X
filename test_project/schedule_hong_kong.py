#!/usr/bin/env python3
"""Script to schedule videos for Hong Kong time zone"""

import sys
import os
import logging
import argparse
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
        logging.FileHandler("hong_kong_schedule.log")
    ]
)
logger = logging.getLogger(__name__)

# Import components
from src.schedule_utils import schedule_for_hong_kong_time, format_schedule_info

def main():
    """Main function to demonstrate Hong Kong time scheduling"""
    parser = argparse.ArgumentParser(description='Schedule videos for Hong Kong time zone')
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
    
    try:
        # Calculate publish time
        publish_time, publish_iso = schedule_for_hong_kong_time(args.hour, args.minute, args.days)
        
        # Format and display scheduling information
        schedule_info = format_schedule_info(publish_time)
        
        print("\n" + "="*60)
        print("🌏 HONG KONG TIME SCHEDULING 🌏")
        print("="*60)
        print(f"📅 Target Time: {args.hour:02d}:{args.minute:02d} HKT")
        print(f"📅 Days Ahead: {args.days}")
        print(schedule_info)
        print(f"📤 ISO Format for YouTube: {publish_iso}")
        print("="*60)
        
        logger.info(f"Successfully calculated Hong Kong time schedule: {publish_time}")
        return 0
        
    except Exception as e:
        logger.error(f"💥 Error calculating schedule: {str(e)}")
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
