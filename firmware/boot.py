import network
import time
import config


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if wlan.isconnected():
        return wlan

    print(f"Connecting to {config.WIFI_SSID}...")
    wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)

    for _ in range(20):
        if wlan.isconnected():
            print(f"Connected: {wlan.ifconfig()[0]}")
            return wlan
        time.sleep(1)

    raise RuntimeError("WiFi connection failed")


connect_wifi()
