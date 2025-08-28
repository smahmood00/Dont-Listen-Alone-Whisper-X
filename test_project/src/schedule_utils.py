#!/usr/bin/env python3
"""Timezone-aware scheduling utilities for Hong Kong time"""

import logging
from datetime import datetime, timedelta
from typing import Optional
import pytz

logger = logging.getLogger(__name__)

def get_hong_kong_timezone():
    """Get Hong Kong timezone"""
    return pytz.timezone("Asia/Hong_Kong")

def get_current_hk_time():
    """Get current time in Hong Kong timezone"""
    hk_tz = get_hong_kong_timezone()
    return datetime.now(hk_tz)

def calculate_next_publish_time(hour: int = 6, minute: int = 0, days_ahead: int = 1) -> datetime:
    """Calculate the next publish time in Hong Kong timezone
    
    Args:
        hour: Hour of day (0-23, default: 6 for 6 AM)
        minute: Minute of hour (0-59, default: 0)
        days_ahead: Days ahead to schedule (default: 1 for tomorrow)
        
    Returns:
        datetime object in Hong Kong timezone for the next publish time
    """
    hk_tz = get_hong_kong_timezone()
    current_hk = datetime.now(hk_tz)
    
    # Calculate target date (keep timezone info)
    target_date = current_hk + timedelta(days=days_ahead)
    
    # Create a new datetime with the specific time, preserving timezone
    publish_time = target_date.replace(hour=hour, minute=minute, second=0, microsecond=0)
    
    logger.info(f"Current HK time: {current_hk.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    logger.info(f"Next publish time: {publish_time.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    
    return publish_time

def get_publish_time_iso(publish_time: datetime) -> str:
    """Convert publish time to ISO 8601 format for YouTube API
    
    Args:
        publish_time: datetime object in Hong Kong timezone
        
    Returns:
        ISO 8601 formatted string with Z suffix
    """
    # Convert to UTC for YouTube API
    utc_time = publish_time.astimezone(pytz.UTC)
    # YouTube API requires format: YYYY-MM-DDTHH:MM:SS.000Z (without timezone offset)
    return utc_time.strftime('%Y-%m-%dT%H:%M:%S.%fZ')

def schedule_for_hong_kong_time(hour: int = 6, minute: int = 0, days_ahead: int = 1) -> tuple[datetime, str]:
    """Get both datetime and ISO string for Hong Kong scheduling
    
    Args:
        hour: Hour of day (0-23, default: 6 for 6 AM)
        minute: Minute of hour (0-59, default: 0)
        days_ahead: Days ahead to schedule (default: 1 for tomorrow)
        
    Returns:
        Tuple of (datetime object, ISO string) for YouTube scheduling
    """
    publish_time = calculate_next_publish_time(hour, minute, days_ahead)
    publish_iso = get_publish_time_iso(publish_time)
    
    return publish_time, publish_iso

def format_schedule_info(publish_time: datetime) -> str:
    """Format scheduling information for logging
    
    Args:
        publish_time: datetime object in Hong Kong timezone
        
    Returns:
        Formatted string with scheduling information
    """
    utc_time = publish_time.astimezone(pytz.UTC)
    local_time = publish_time.astimezone()  # Local system timezone
    
    return f"""
📅 Scheduling Information:
   Hong Kong Time: {publish_time.strftime('%Y-%m-%d %H:%M:%S %Z')}
   UTC Time: {utc_time.strftime('%Y-%m-%d %H:%M:%S %Z')}
   Local Time: {local_time.strftime('%Y-%m-%d %H:%M:%S %Z')}
   Days from now: {(publish_time - datetime.now(publish_time.tzinfo)).days}
"""

def validate_schedule_time(publish_time: datetime) -> bool:
    """Validate that the schedule time is in the future
    
    Args:
        publish_time: datetime object to validate
        
    Returns:
        True if valid, False otherwise
    """
    current_hk = get_current_hk_time()
    
    if publish_time <= current_hk:
        logger.warning(f"Schedule time {publish_time} is in the past or present!")
        return False
    
    return True 