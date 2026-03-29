"""
Vertical Farming AI – Main loop.
Loads plant data, decides watering and lighting actions, and sends commands.
"""
import time
from config import settings
from utils import helpers
from ai.watering import WateringController
from ai.lighting import LightingController
from communication.bluetooth import BluetoothSender
import tkinter as tk
from ui.main_window import FarmingApp

def main():
    print("Starting Vertical Farming AI Backend...")

    # 1. Load initial plant data
    try:
        data = helpers.load_json(settings.DATA_FILE)
    except Exception as e:
        print(f"Error loading data: {e}")
        return

    # 2. Initialize controllers
    watering_ctrl = WateringController(settings.WATERING_START_HOUR,
                                       settings.WATERING_END_HOUR)
    lighting_ctrl = LightingController()

    # 3. Set up Bluetooth sender (simulate if port not available)
    bt = BluetoothSender(settings.SERIAL_PORT, settings.BAUD_RATE)
    bt.connect()

    # 4. State variables (to avoid sending repeated commands)
    pump_active = False
    pump_start_time = None
    current_light_state = None   # True = ON, False = OFF

    print("Entering main decision loop. Press Ctrl+C to stop.\n")

    try:
        while True:
            now = helpers.get_current_datetime()
            print(f"\n--- Check at {helpers.format_iso_datetime(now)} ---")

            # ---- LIGHTING DECISION ----
            # Determine if lights should be ON now
            required_on = lighting_ctrl.should_lights_be_on(
                now,
                data["light_schedule_start"],
                data["light_duration_hours"]
            )

            if current_light_state is None or required_on != current_light_state:
                command = "L1" if required_on else "L0"
                bt.send_command(command)
                current_light_state = required_on

            # ---- WATERING DECISION ----
            last_watering_dt = helpers.parse_iso_datetime(data["last_watering"])
            interval = data["watering_interval_hours"]
            duration_sec = data["watering_duration_seconds"]

            # Case 1: Pump is currently ON → check if it's time to turn OFF
            if pump_active and pump_start_time is not None:
                elapsed = (now - pump_start_time).total_seconds()
                if elapsed >= duration_sec:
                    bt.send_command("P0")
                    pump_active = False
                    pump_start_time = None
                    # Update last watering time to now (end of watering)
                    data["last_watering"] = helpers.format_iso_datetime(now)
                    helpers.save_json(settings.DATA_FILE, data)
                    print(f"Watering completed. Next watering after {interval} hours.")
                else:
                    print(f"Pump active: {elapsed:.1f}s / {duration_sec}s")

            # Case 2: Pump is OFF → decide whether to start watering
            else:
                if watering_ctrl.should_start_watering(last_watering_dt, now,
                                                       interval, pump_active):
                    # Start watering
                    bt.send_command("P1")
                    pump_active = True
                    pump_start_time = now
                    print(f"Watering started. Duration = {duration_sec} seconds.")
                else:
                    print("No watering needed at this time.")

            # ---- WAIT FOR NEXT CYCLE ----
            time.sleep(settings.CHECK_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        # Ensure pump is turned off before exiting
        if pump_active:
            bt.send_command("P0")
        bt.close()
        print("System stopped.")

"""
Entry point for the vertical farming AI.
Launches the Tkinter GUI.
"""


if __name__ == "__main__":
    root = tk.Tk()
    app = FarmingApp(root)
    root.mainloop()