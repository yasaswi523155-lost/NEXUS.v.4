from __future__ import annotations

import random
import threading
import time
from datetime import datetime, timezone
from typing import Callable


class MockHardwareService:
    """Generates clearly labelled demonstration sensor readings."""

    def __init__(self, publish: Callable[[dict], None], interval_seconds: float = 1.0) -> None:
        self.publish = publish
        self.interval_seconds = max(0.25, float(interval_seconds))
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.sequence = int(time.time())
        self.last_packet_at: str | None = None
        self.last_error: str | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="nexus-mock-hardware", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)

    def status(self) -> dict:
        return {
            "state": "RUNNING" if self._thread and self._thread.is_alive() else "STOPPED",
            "detail": "Simulated hardware demonstration; not live ESP32 telemetry.",
            "last_packet_at": self.last_packet_at,
            "last_error": self.last_error,
        }

    def _run(self) -> None:
        while not self._stop.is_set():
            distance_cm = round(random.uniform(20, 400), 1)
            ldr_raw = random.randint(0, 4095)
            acceleration = {
                "x_g": round(random.uniform(-0.02, 0.02), 3),
                "y_g": round(random.uniform(-0.02, 0.02), 3),
                "z_g": 1.0,
            }
            gyroscope = {
                "x_dps": round(random.uniform(-0.5, 0.5), 2),
                "y_dps": round(random.uniform(-0.5, 0.5), 2),
                "z_dps": round(random.uniform(-0.5, 0.5), 2),
            }
            now = datetime.now(timezone.utc).isoformat()
            accepted = self.publish({
                "device_id": "MOCK-HARDWARE-DEMO",
                "timestamp": now,
                "sequence_number": self.sequence,
                "firmware_version": "MOCK-DEMO-1",
                "ultrasonic": {"distance_cm": distance_cm},
                "acceleration": acceleration,
                "gyroscope": gyroscope,
                "ldr_raw": ldr_raw,
                "vibration": False,
                "sensor_validity": {
                    "ultrasonic": True,
                    "mpu6050_accel": True,
                    "mpu6050_gyro": True,
                    "ldr": True,
                    "vibration": True,
                    "gps": False,
                },
            })
            if accepted is False:
                self.last_error = "The local API did not accept the simulated sensor packet."
            else:
                self.last_packet_at = now
                self.last_error = None
            self.sequence += 1
            self._stop.wait(self.interval_seconds)
