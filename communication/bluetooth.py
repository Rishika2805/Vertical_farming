"""
Bluetooth communication layer. Sends commands to Arduino over serial.
If the real COM port is unavailable, it falls back to mock mode (prints only).
Supports reading temperature and humidity from Arduino.
"""
import serial
import time

class BluetoothSender:
    """Manages serial connection, command sending, and sensor reading."""

    def __init__(self, port, baudrate, simulate=False):
        self.port = port
        self.baudrate = baudrate
        self.simulate = simulate
        self.serial_conn = None

    def connect(self):
        """Open the serial connection. Falls back to mock if port not found."""
        if self.simulate:
            print("[Mock] Bluetooth: Running in simulation mode.")
            return True

        try:
            self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=1)
            time.sleep(2)  # Allow Arduino to reset
            print(f"Connected to {self.port} at {self.baudrate} baud.")
            return True
        except (serial.SerialException, FileNotFoundError) as e:
            print(f"Warning: Could not open {self.port}: {e}")
            print("Falling back to simulation mode (commands will be printed).")
            self.simulate = True
            return True  # Continue in mock mode

    def send_command(self, command):
        """Send a command string (e.g., 'P1', 'L0') to Arduino."""
        if not command:
            return
        if self.simulate:
            print(f"[Mock] Sending: {command}")
        else:
            if self.serial_conn and self.serial_conn.is_open:
                self.serial_conn.write((command + '\n').encode())
                print(f"Sent: {command}")
            else:
                print("Error: Serial connection not open.")

    def read_sensor(self):
        """
        Request temperature and humidity from Arduino.
        Returns (temperature, humidity) as floats, or (None, None) on error.
        In simulation mode, returns default values from settings.
        """
        if self.simulate:
            # In simulation, use the configured default values
            from config.settings import SIMULATED_TEMPERATURE, SIMULATED_HUMIDITY
            return SIMULATED_TEMPERATURE, SIMULATED_HUMIDITY

        if not self.serial_conn or not self.serial_conn.is_open:
            print("Serial port not open. Cannot read sensor.")
            return None, None

        try:
            # Send request
            self.serial_conn.write(b'READ_SENSOR\n')
            self.serial_conn.flush()

            # Wait for response (timeout 2 seconds)
            start_time = time.time()
            while (time.time() - start_time) < 2:
                if self.serial_conn.in_waiting:
                    line = self.serial_conn.readline().decode().strip()
                    if line.startswith("TEMP:"):
                        # Expected format: "TEMP:25.3,HUM:60.2"
                        parts = line.split(',')
                        temp = float(parts[0].split(':')[1])
                        hum = float(parts[1].split(':')[1])
                        return temp, hum
                    elif line == "SENSOR_ERROR":
                        print("Arduino reported sensor error.")
                        return None, None
            print("Timeout waiting for sensor data from Arduino.")
            return None, None
        except Exception as e:
            print(f"Error reading sensor: {e}")
            return None, None

    def close(self):
        """Close the serial connection."""
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            print("Serial connection closed.")