import os
import time
import threading
import requests
import hue
from config_fetcher import fetch_config


class LightState:
    OFF = "off"
    ON = "on"


class AutomationLoop:
    def __init__(self, shared_state: dict, state_lock: threading.Lock):
        self._shared = shared_state
        self._lock = state_lock
        self._light_state = LightState.OFF
        self._config_url = os.environ["CONFIG_ENDPOINT_URL"]
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()

    def _set_lights(self, brightness: int):
        try:
            hue.set_brightness(brightness)
            label = f"ON at {brightness}%" if brightness > 0 else "OFF"
            print(f"[automation] Lights {label}")
        except Exception as e:
            print(f"[automation] Hue call failed: {e}")

    def _evaluate(self, cfg: dict):
        with self._lock:
            lux = self._shared.get("latest_lux")

        if lux is None:
            print("[automation] No lux reading yet, skipping")
            return

        threshold = cfg["lux_threshold"]
        hysteresis = cfg["hysteresis"]
        brightness = cfg["light_brightness"]
        lower = threshold - hysteresis
        upper = threshold + hysteresis

        if lux < lower and self._light_state == LightState.OFF:
            self._set_lights(brightness)
            self._light_state = LightState.ON
        elif lux > upper and self._light_state == LightState.ON:
            self._set_lights(0)
            self._light_state = LightState.OFF
        else:
            print(f"[automation] lux={lux:.1f}, band=[{lower},{upper}], state={self._light_state} — no change")

    def _run(self):
        print("[automation] Loop started")
        while True:
            cfg = fetch_config(self._config_url)
            interval = cfg["check_interval_seconds"]

            if not cfg["enabled"]:
                print("[automation] Disabled via config, skipping evaluation")
            else:
                self._evaluate(cfg)

            time.sleep(interval)
