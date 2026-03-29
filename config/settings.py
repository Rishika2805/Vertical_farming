"""
Global configuration for the vertical farming AI.
"""
import os

# Bluetooth / Serial settings
SERIAL_PORT = 'COM3'            # Change to your Arduino's COM port (e.g., '/dev/ttyUSB0' on Linux)
BAUD_RATE = 9600

# Main loop interval (seconds)
CHECK_INTERVAL_SECONDS = 30

# Allowed watering window (24‑hour format)
WATERING_START_HOUR = 6         # 6 AM
WATERING_END_HOUR = 20          # 8 PM

# Path to the data file (relative to project root)
DATA_FILE = os.path.join('data', 'sample_data.json')

# ML settings
USE_ML = True                   # Set to False to use rule-based only
ML_MODEL_PATH = os.path.join('ai', 'model.pkl')  # Path to save/load model

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Simulated sensor values (for ML features)
SIMULATED_TEMPERATURE = 25.0    # °C
SIMULATED_HUMIDITY = 60.0       # %