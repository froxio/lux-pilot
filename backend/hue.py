import os
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Hue Bridge uses a self-signed TLS cert on the local network — verify=False is intentional.
_BASE = f"https://{os.environ['HUE_BRIDGE_IP']}/clip/v2/resource"
_HEADERS = {"hue-application-key": os.environ["HUE_API_KEY"]}
_RESOURCE_TYPE = os.environ.get("HUE_RESOURCE_TYPE", "grouped_light")
_RESOURCE_IDS = [rid.strip() for rid in os.environ["HUE_RESOURCE_ID"].split(",")]


def set_brightness(brightness: int):
    """Send brightness 1–100 to turn on, 0 to turn off. Calls all configured resource IDs."""
    if brightness == 0:
        payload = {"on": {"on": False}}
    else:
        payload = {
            "on": {"on": True},
            "dimming": {"brightness": float(max(1, brightness))},
        }
    for rid in _RESOURCE_IDS:
        url = f"{_BASE}/{_RESOURCE_TYPE}/{rid}"
        resp = requests.put(url, json=payload, headers=_HEADERS, verify=False, timeout=5)
        resp.raise_for_status()
