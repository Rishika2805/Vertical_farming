"""
Helper functions for file I/O, date/time handling.
"""
import datetime
import json
import os

def timedelta(**kwargs):
    """Shortcut for datetime.timedelta."""
    return datetime.timedelta(**kwargs)

def load_json(filepath):
    """Load JSON data from file."""
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Data file not found: {filepath}")
    with open(filepath, 'r') as f:
        return json.load(f)

def save_json(filepath, data):
    """Save JSON data to file."""
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=4)

def get_current_datetime():
    """Return current datetime object."""
    return datetime.datetime.now()

def parse_iso_datetime(dt_str):
    """Parse ISO 8601 datetime string (e.g., '2026-03-24T08:00:00')."""
    return datetime.datetime.fromisoformat(dt_str)

def format_iso_datetime(dt):
    """Format datetime object as ISO 8601 string."""
    return dt.isoformat()

def get_time_of_day(dt):
    """Return hour and minute as (hour, minute) tuple."""
    return dt.hour, dt.minute

def is_within_window(current_hour, start_hour, end_hour):
    """Check if current hour is within allowed watering window."""
    return start_hour <= current_hour < end_hour