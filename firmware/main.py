import machine
import network
import time
import urequests
import ujson
import config
from bh1750 import BH1750

WDT_TIMEOUT_MS = 8000
WIFI_RECOVERY_TIMEOUT_S = 300  # reboot if WiFi is lost longer than this

i2c = machine.I2C(0, sda=machine.Pin(config.I2C_SDA_PIN), scl=machine.Pin(config.I2C_SCL_PIN))
sensor = BH1750(i2c, addr=config.BH1750_ADDR)
wdt = machine.WDT(timeout=WDT_TIMEOUT_MS)

wifi_lost_at = None


def ensure_wifi():
    global wifi_lost_at
    wlan = network.WLAN(network.STA_IF)

    if wlan.isconnected():
        wifi_lost_at = None
        return True

    if wifi_lost_at is None:
        wifi_lost_at = time.time()
        print("WiFi lost, attempting reconnect...")
        wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)

    elapsed = time.time() - wifi_lost_at
    if elapsed > WIFI_RECOVERY_TIMEOUT_S:
        print(f"WiFi lost for {elapsed}s — rebooting")
        machine.reset()

    return wlan.isconnected()


def post_reading(lux):
    payload = ujson.dumps({"lux": lux, "timestamp": time.time()})
    resp = urequests.post(
        config.BACKEND_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
        timeout=10,
    )
    resp.close()


while True:
    wdt.feed()

    try:
        if ensure_wifi():
            lux = sensor.read_lux()
            print(f"lux: {lux:.1f}")
            post_reading(lux)
        else:
            print("WiFi not connected, skipping reading")
    except Exception as e:
        print(f"Error: {e}")

    for _ in range(config.READ_INTERVAL_S):
        wdt.feed()
        time.sleep(1)
