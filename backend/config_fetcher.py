import requests

DEFAULTS = {
    "enabled": True,
    "lux_threshold": 300,
    "light_brightness": 60,
    "check_interval_seconds": 60,
    "hysteresis": 50,
}


def fetch_config(endpoint_url: str) -> dict:
    try:
        resp = requests.get(endpoint_url, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        return {**DEFAULTS, **data}
    except Exception as e:
        print(f"[config] Failed to fetch config ({e}), using defaults")
        return DEFAULTS.copy()
