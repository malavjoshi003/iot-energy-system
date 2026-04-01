import threading
import time
import random
import math
from datetime import datetime
from models import get_db

# Global device state
device_state = {"status": "ON"}
_lock = threading.Lock()


def get_device_status():
    with _lock:
        return device_state["status"]


def set_device_status(status):
    with _lock:
        device_state["status"] = status


def simulate_sensor_reading():
    """Generate a realistic sensor reading."""
    status = get_device_status()
    now = datetime.now()
    hour = now.hour + now.minute / 60.0

    if status == "OFF":
        return {
            "temperature": round(25.0 + random.uniform(-1, 1), 2),
            "humidity": round(45.0 + random.uniform(-2, 2), 2),
            "current": 0.0,
            "power": 0.0,
            "voltage": round(230.0 + random.uniform(-2, 2), 2),
            "device_status": "OFF",
        }

    # Simulate daily load pattern (peaks around noon and evening)
    base_load = 2000 + 800 * math.sin(math.pi * (hour - 6) / 12)
    if 18 <= hour <= 22:
        base_load += 600

    power = round(max(500, base_load + random.uniform(-200, 200)), 2)
    voltage = round(230.0 + random.uniform(-5, 5), 2)
    current = round(power / voltage, 2)
    temperature = round(35.0 + (power / 300.0) + random.uniform(-2, 3), 2)
    humidity = round(50.0 + random.uniform(-5, 5), 2)

    # Occasional spikes
    if random.random() < 0.05:
        power = round(power * 1.5, 2)
        current = round(power / voltage, 2)
        temperature = round(temperature + 10, 2)

    return {
        "temperature": temperature,
        "humidity": humidity,
        "current": current,
        "power": power,
        "voltage": voltage,
        "device_status": "ON",
    }


def log_sensor_reading():
    """Insert a sensor reading into the database."""
    reading = simulate_sensor_reading()
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO energy_logs
               (temperature, humidity, current, power, voltage, device_status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                reading["temperature"],
                reading["humidity"],
                reading["current"],
                reading["power"],
                reading["voltage"],
                reading["device_status"],
            ),
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Simulator error: {e}")


def start_simulator():
    """Start the background sensor simulation thread."""
    def run():
        while True:
            log_sensor_reading()
            time.sleep(2)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    print("IoT Sensor Simulator started (2s interval)")
