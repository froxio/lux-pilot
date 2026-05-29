#!/usr/bin/env python3
"""
One-shot helper: prints every Hue room and its grouped_light ID.
Set HUE_BRIDGE_IP and HUE_API_KEY in .env before running.

Usage:
    python hue_discover.py

Paste the ID for the room you want to control into HUE_RESOURCE_ID in .env.
"""
import os
import sys
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from dotenv import load_dotenv
load_dotenv()

bridge_ip = os.environ.get("HUE_BRIDGE_IP")
api_key = os.environ.get("HUE_API_KEY")

if not bridge_ip or not api_key:
    sys.exit("Set HUE_BRIDGE_IP and HUE_API_KEY in .env first")

headers = {"hue-application-key": api_key}
base = f"https://{bridge_ip}/clip/v2/resource"

rooms = {
    r["id"]: r["metadata"]["name"]
    for r in requests.get(f"{base}/room", headers=headers, verify=False).json()["data"]
}

grouped_lights = requests.get(f"{base}/grouped_light", headers=headers, verify=False).json()["data"]

print(f"\n{'Room':<24} grouped_light ID")
print("-" * 64)
for gl in grouped_lights:
    room_name = rooms.get(gl["owner"]["rid"], "(unknown)")
    print(f"{room_name:<24} {gl['id']}")
print()
