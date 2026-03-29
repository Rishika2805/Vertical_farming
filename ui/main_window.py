"""
Simple Tkinter GUI for the vertical farming AI.
Shows status, allows manual override, and runs the decision loop via after().
"""
import tkinter as tk
from tkinter import ttk
import time

from config import settings
from utils import helpers
from ai.watering import WateringController
from ai.lighting import LightingController
from ai.ml_model import WateringPredictor
from communication.bluetooth import BluetoothSender

class FarmingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vertical Farming AI")
        self.root.geometry("550x500")
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Load initial data
        self.data = helpers.load_json(settings.DATA_FILE)

        # Initialize ML model
        self.ml_model = None
        if settings.USE_ML:
            try:
                self.ml_model = WateringPredictor(settings.ML_MODEL_PATH)
            except Exception as e:
                print(f"Error loading ML model: {e}. Using rule-based only.")
                self.ml_model = None

        # Initialize controllers
        self.watering_ctrl = WateringController(settings.WATERING_START_HOUR,
                                                settings.WATERING_END_HOUR,
                                                use_ml=settings.USE_ML and self.ml_model is not None,
                                                ml_model=self.ml_model)
        self.lighting_ctrl = LightingController()

        # Bluetooth sender (auto-fallbacks to mock)
        self.bt = BluetoothSender(settings.SERIAL_PORT, settings.BAUD_RATE)
        self.bt.connect()

        # State variables
        self.pump_active = False
        self.pump_start_time = None
        self.current_light_state = None   # True = ON, False = OFF

        # GUI elements
        self.create_widgets()

        # Start the periodic decision loop
        self.schedule_next_check()

    def create_widgets(self):
        # Plant info frame
        info_frame = ttk.LabelFrame(self.root, text="Plant Data", padding=10)
        info_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(info_frame, text=f"Plant Type: {self.data['plant_type']}").grid(row=0, column=0, sticky="w")
        ttk.Label(info_frame, text=f"Growth Stage: {self.data['growth_stage']}").grid(row=1, column=0, sticky="w")
        ttk.Label(info_frame, text=f"Last Watering: {self.data['last_watering']}").grid(row=2, column=0, sticky="w")
        ttk.Label(info_frame, text=f"Watering Interval: {self.data['watering_interval_hours']} hours").grid(row=3, column=0, sticky="w")
        ttk.Label(info_frame, text=f"Watering Duration: {self.data['watering_duration_seconds']} sec").grid(row=4, column=0, sticky="w")
        ttk.Label(info_frame, text=f"Light Schedule: {self.data['light_schedule_start']} for {self.data['light_duration_hours']} hrs").grid(row=5, column=0, sticky="w")

        # Simulated sensor data
        self.sensor_frame = ttk.LabelFrame(self.root, text="Simulated Sensors", padding=10)
        self.sensor_frame.pack(fill="x", padx=10, pady=5)

        ttk.Label(self.sensor_frame, text="Temperature (°C):").grid(row=0, column=0, sticky="w")
        self.temp_var = tk.StringVar(value=str(settings.SIMULATED_TEMPERATURE))
        ttk.Entry(self.sensor_frame, textvariable=self.temp_var, width=10).grid(row=0, column=1, padx=5)
        ttk.Label(self.sensor_frame, text="Humidity (%):").grid(row=1, column=0, sticky="w")
        self.humidity_var = tk.StringVar(value=str(settings.SIMULATED_HUMIDITY))
        ttk.Entry(self.sensor_frame, textvariable=self.humidity_var, width=10).grid(row=1, column=1, padx=5)

        # Status frame
        status_frame = ttk.LabelFrame(self.root, text="Current Status", padding=10)
        status_frame.pack(fill="x", padx=10, pady=5)

        self.pump_label = ttk.Label(status_frame, text="Pump: OFF", foreground="red")
        self.pump_label.grid(row=0, column=0, sticky="w")

        self.light_label = ttk.Label(status_frame, text="Lights: OFF", foreground="red")
        self.light_label.grid(row=1, column=0, sticky="w")

        self.next_watering_label = ttk.Label(status_frame, text="Next watering: --")
        self.next_watering_label.grid(row=2, column=0, sticky="w")

        self.ml_prediction_label = ttk.Label(status_frame, text="ML prediction: --")
        self.ml_prediction_label.grid(row=3, column=0, sticky="w")

        self.time_label = ttk.Label(status_frame, text="")
        self.time_label.grid(row=4, column=0, sticky="w")

        # Manual override frame
        manual_frame = ttk.LabelFrame(self.root, text="Manual Override", padding=10)
        manual_frame.pack(fill="x", padx=10, pady=5)

        ttk.Button(manual_frame, text="Water Now", command=self.manual_water).pack(side="left", padx=5)
        ttk.Button(manual_frame, text="Toggle Light", command=self.manual_toggle_light).pack(side="left", padx=5)
        ttk.Button(manual_frame, text="Refresh Data", command=self.reload_data).pack(side="left", padx=5)

        # ML mode toggle
        self.ml_mode_var = tk.BooleanVar(value=settings.USE_ML and self.ml_model is not None)
        ttk.Checkbutton(manual_frame, text="Use ML Mode", variable=self.ml_mode_var,
                        command=self.toggle_ml_mode).pack(side="left", padx=5)

        # Log frame
        log_frame = ttk.LabelFrame(self.root, text="Log", padding=10)
        log_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.log_text = tk.Text(log_frame, height=10, width=60, state="disabled")
        self.log_text.pack(fill="both", expand=True)

        scrollbar = ttk.Scrollbar(self.log_text, orient="vertical", command=self.log_text.yview)
        scrollbar.pack(side="right", fill="y")
        self.log_text.configure(yscrollcommand=scrollbar.set)

    def log(self, message):
        """Add a message to the log area."""
        self.log_text.config(state="normal")
        self.log_text.insert("end", f"{time.strftime('%H:%M:%S')} - {message}\n")
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def update_status(self):
        """Update UI labels with current status."""
        now = helpers.get_current_datetime()
        self.time_label.config(text=f"Time: {now.strftime('%Y-%m-%d %H:%M:%S')}")

        # Pump and lights
        pump_text = "ON" if self.pump_active else "OFF"
        pump_color = "green" if self.pump_active else "red"
        self.pump_label.config(text=f"Pump: {pump_text}", foreground=pump_color)

        light_text = "ON" if self.current_light_state else "OFF"
        light_color = "green" if self.current_light_state else "red"
        self.light_label.config(text=f"Lights: {light_text}", foreground=light_color)

        # Next watering estimate
        if not self.pump_active:
            last = helpers.parse_iso_datetime(self.data["last_watering"])
            next_water = last + helpers.timedelta(hours=self.data["watering_interval_hours"])
            if next_water < now:
                next_water_str = "Now (should be watering)"
            else:
                next_water_str = next_water.strftime("%Y-%m-%d %H:%M")
            self.next_watering_label.config(text=f"Next watering: {next_water_str}")
        else:
            self.next_watering_label.config(text="Next watering: Pump running")

        # ML prediction (only if ML enabled)
        if self.ml_mode_var.get() and self.ml_model is not None:
            last_watering_dt = helpers.parse_iso_datetime(self.data["last_watering"])
            hours_since = (now - last_watering_dt).total_seconds() / 3600.0
            growth_stage = self.data["growth_stage"]
            try:
                temp = float(self.temp_var.get())
                humidity = float(self.humidity_var.get())
                pred = self.ml_model.predict(hours_since, temp, humidity, growth_stage)
                self.ml_prediction_label.config(text=f"ML prediction: {'Water' if pred else 'No water'}")
            except Exception as e:
                self.ml_prediction_label.config(text=f"ML prediction: Error ({e})")
        else:
            self.ml_prediction_label.config(text="ML prediction: disabled")

    def toggle_ml_mode(self):
        """Enable/disable ML mode and update controller."""
        use_ml = self.ml_mode_var.get()
        self.watering_ctrl.use_ml = use_ml and (self.ml_model is not None)
        self.log(f"ML mode {'enabled' if self.watering_ctrl.use_ml else 'disabled'}")

    def do_check(self):
        """Perform one decision cycle (called periodically)."""
        now = helpers.get_current_datetime()
        self.log(f"Checking at {now.strftime('%H:%M:%S')}...")

        # ---- LIGHTING DECISION ----
        required_on = self.lighting_ctrl.should_lights_be_on(
            now,
            self.data["light_schedule_start"],
            self.data["light_duration_hours"]
        )
        if self.current_light_state is None or required_on != self.current_light_state:
            command = "L1" if required_on else "L0"
            self.bt.send_command(command)
            self.current_light_state = required_on
            self.log(f"Light command sent: {command}")

        # ---- SENSOR READING ----
        # Try to read real sensor data from Arduino
        temp, humidity = self.bt.read_sensor()
        if temp is None or humidity is None:
            # Fallback to GUI‑entered values or defaults
            try:
                temp = float(self.temp_var.get())
                humidity = float(self.humidity_var.get())
            except ValueError:
                temp = settings.SIMULATED_TEMPERATURE
                humidity = settings.SIMULATED_HUMIDITY
            self.log(f"Using fallback sensor values: T={temp}, H={humidity}")
        else:
            # Update the GUI fields with the real readings
            self.temp_var.set(f"{temp:.1f}")
            self.humidity_var.set(f"{humidity:.1f}")
            self.log(f"Real sensor: T={temp:.1f}°C, H={humidity:.1f}%")

        # ---- WATERING DECISION ----
        last_watering_dt = helpers.parse_iso_datetime(self.data["last_watering"])
        interval = self.data["watering_interval_hours"]
        duration_sec = self.data["watering_duration_seconds"]

        if self.pump_active and self.pump_start_time is not None:
            elapsed = (now - self.pump_start_time).total_seconds()
            if elapsed >= duration_sec:
                self.bt.send_command("P0")
                self.pump_active = False
                self.pump_start_time = None
                # Update last watering time
                self.data["last_watering"] = helpers.format_iso_datetime(now)
                helpers.save_json(settings.DATA_FILE, self.data)
                self.log(f"Watering completed. Next watering after {interval} hours.")
        else:
            # Use the obtained temp/humidity for decision
            if self.watering_ctrl.should_start_watering(
                last_watering_dt, now, interval, self.pump_active,
                growth_stage=self.data["growth_stage"],
                temperature=temp, humidity=humidity
            ):
                self.bt.send_command("P1")
                self.pump_active = True
                self.pump_start_time = now
                self.log(f"Watering started. Duration = {duration_sec} seconds.")
            else:
                self.log("No watering needed at this time.")

        # Update UI and schedule next check
        self.update_status()
        self.schedule_next_check()

    def schedule_next_check(self):
        """Schedule the next decision cycle using tkinter's after."""
        self.root.after(settings.CHECK_INTERVAL_SECONDS * 1000, self.do_check)

    def manual_water(self):
        """Manually start watering for the configured duration."""
        if self.pump_active:
            self.log("Pump already running.")
            return
        self.bt.send_command("P1")
        self.pump_active = True
        self.pump_start_time = helpers.get_current_datetime()
        self.log("Manual watering started.")
        self.update_status()

    def manual_toggle_light(self):
        """Manually toggle light state."""
        new_state = not self.current_light_state if self.current_light_state is not None else True
        command = "L1" if new_state else "L0"
        self.bt.send_command(command)
        self.current_light_state = new_state
        self.log(f"Manual light toggle: {command}")

    def reload_data(self):
        """Reload plant data from JSON file."""
        try:
            self.data = helpers.load_json(settings.DATA_FILE)
            self.log("Data reloaded from file.")
            self.update_status()
        except Exception as e:
            self.log(f"Error reloading data: {e}")

    def on_closing(self):
        """Clean up before closing the window."""
        if self.pump_active:
            self.bt.send_command("P0")
        self.bt.close()
        self.root.destroy()