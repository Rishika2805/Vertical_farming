"""
Smart Lighting AI: decides when lights should be ON/OFF.
Uses a fixed daily schedule based on start time and required light duration.
"""
import datetime

class LightingController:
    """Handles lighting schedule decisions."""

    def should_lights_be_on(self, current_dt, start_time_str, duration_hours):
        """
        Returns True if lights should be ON at the given datetime.
        Schedule: lights are ON from start_time_str for duration_hours.
        """
        # Parse start time (e.g., "06:00")
        start_hour, start_minute = map(int, start_time_str.split(':'))
        start_dt = current_dt.replace(hour=start_hour, minute=start_minute, second=0, microsecond=0)

        # End time = start time + duration
        end_dt = start_dt + datetime.timedelta(hours=duration_hours)

        # If current time is between start_dt and end_dt, lights are ON
        # Handle wraparound? Assume schedule fits within one day.
        return start_dt <= current_dt < end_dt