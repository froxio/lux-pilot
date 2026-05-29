# Home Ambient Light Automation System

A DIY home automation system that solves a specific problem: a house heavily shaded by trees that becomes unexpectedly dark during the day, making it feel dim and depressing even at noon. Rather than manually toggling lights or running lights on a fixed schedule (which doesn't account for overcast days, cloud cover, or seasonal canopy changes), this system reads real outdoor ambient light levels and reacts intelligently — turning lights on and adjusting brightness only when the environment actually calls for it.

The system is intentionally minimal: a cheap microcontroller, a light sensor, a Python backend, and an existing Google Home integration. No cloud subscriptions, no proprietary hubs, no overengineered dashboards. Set it up, dial in the thresholds, and forget it exists.

---

## Problem Statement

- House is surrounded by trees; interior gets dark unpredictably during daytime hours
- Nighttime is predictable — lights are already on a schedule
- Daytime darkness is the gap: cloud cover, seasonal foliage, and time of day all interact in ways a timer can't handle
- Goal: lights automatically respond to actual lux levels rather than a fixed clock schedule
- Secondary goal: a toggle to disable the automation on days where it's unwanted, without touching any code

---

## System Architecture

```
┌─────────────────────────────┐
│        BH1750 Sensor        │  Reads ambient lux every N seconds
│     (mounted to face        │
│      outside light)         │
└────────────┬────────────────┘
             │ I2C
┌────────────▼────────────────┐
│         ESP32               │  WiFi-enabled microcontroller
│    (MicroPython firmware)   │  Posts lux readings to backend
└────────────┬────────────────┘
             │ HTTP POST /reading
┌────────────▼────────────────┐
│      Python Backend         │  Core automation logic
│                             │  - Fetches config from endpoint
│                             │  - Applies hysteresis
│                             │  - Tracks current light state
│                             │  - Fires Google Home webhook
└────────┬───────────┬────────┘
         │           │
┌────────▼──┐  ┌─────▼──────────────────┐
│  Google   │  │   Config Endpoint       │
│  Home     │  │  (personal website)     │
│  Webhook  │  │  toggle + thresholds    │
└───────────┘  └─────────────────────────┘
```

---

## Hardware

### Microcontroller — ESP32 Dev Board

| Spec | Detail |
|---|---|
| WiFi | 802.11 b/g/n built-in, no additional module needed |
| Bluetooth | Built-in (unused in this project) |
| GPIO | 30+ pins; I2C on GPIO 21 (SDA) and GPIO 22 (SCL) |
| Operating voltage | 3.3V logic; 5V via USB-C input |
| Power draw | ~80–240mA under WiFi load; well within power supply limits |
| Form factor | Dev board with onboard USB-C for power and flashing |
| Price | ~$8–12 |

### Light Sensor — BH1750

| Spec | Detail |
|---|---|
| Interface | I2C |
| Measurement range | 1–65535 lux |
| Resolution modes | Low (4 lux), High (1 lux), High 2 (0.5 lux) |
| Operating voltage | 3.3V or 5V |
| Wires required | 4 (VCC, GND, SDA, SCL) |
| Size | ~16mm x 13mm; very compact |
| Notes | Same unit used in Jetson Orin IoT sensor project; already proven in environment |
| Price | ~$2–4 |

### Power Supply — Galvanox Ultra Slim USB-C Wall Charger

| Spec | Detail |
|---|---|
| Form factor | Flat plug; sits flush against wall outlet |
| Output voltage | 5V (fixed USB standard) |
| Max current | 3A |
| Ports | Dual USB-C + USB-A |
| Pack | 2-pack (~$24); one per project |
| Notes | Current draw is adaptive — ESP32 draws ~0.1–0.25A; charger supplies only what's needed up to 3A ceiling |

### Wiring

| Spec | Detail |
|---|---|
| Wire type | Tinned stranded copper (tin coating prevents oxidation, improves solder flow) |
| Gauge | 22 AWG (easy to strip, fits headers cleanly, handles current with room to spare) |
| Colours | Red for VCC, black for GND, plus two signal colours for SDA/SCL |

### BH1750 → ESP32 Wiring

```
BH1750 VCC  →  ESP32 3.3V
BH1750 GND  →  ESP32 GND
BH1750 SDA  →  ESP32 GPIO 21
BH1750 SCL  →  ESP32 GPIO 22
```

### Physical Install

The finished unit (ESP32 + sensor) will be packaged compactly and mounted near an outlet. The Galvanox charger plugs flush into the wall; a short hardwired USB-C cable runs to the ESP32. The BH1750 sensor is adhered to the outside of the enclosure, oriented toward a window or exterior light source — not toward interior lights, to avoid feedback loops where the sensor reads its own triggered lights.

---

## Firmware (ESP32)

Language: MicroPython (preferred) or Arduino C

### Responsibilities

- Connect to WiFi on boot
- Initialize BH1750 over I2C
- Read lux value every N seconds (N configurable; default 30)
- POST reading to Python backend as JSON
- Reconnect automatically on WiFi drop

### POST payload

```json
{
  "lux": 214.5,
  "timestamp": 1717012345
}
```

### Key considerations

- Sensor should be in high-resolution mode (1 lux granularity)
- Timing jitter is fine; backend handles deduplication
- Deep sleep between readings is optional but extends ESP32 lifespan if power cycling is a concern (not critical here since it's wall-powered)

---

## Python Backend

### Responsibilities

1. Receive lux readings from ESP32
2. Fetch current config from config endpoint on each cycle
3. Evaluate lux against threshold
4. Apply hysteresis to prevent flickering at threshold boundary
5. Track current light state (on/off/brightness) to avoid redundant Google Home calls
6. Fire Google Home webhook when state should change

### Hysteresis Logic

Hysteresis prevents the lights from toggling repeatedly when lux hovers near the threshold. If threshold is 300 lux and hysteresis is 50:

- Lights turn ON when lux drops below 250 (threshold minus hysteresis)
- Lights turn OFF when lux rises above 350 (threshold plus hysteresis)
- No action taken in the 250–350 band

```python
if current_lux < (threshold - hysteresis) and lights_are_off:
    turn_lights_on(brightness)

elif current_lux > (threshold + hysteresis) and lights_are_on:
    turn_lights_off()
```

### Google Home Integration

Uses existing webhook setup from prior projects (same integration used for Wake-on-LAN and other automations). Backend POSTs to webhook URL with brightness target. Google Home routine fires the appropriate light scene.

### Environment Variables

```
GOOGLE_HOME_WEBHOOK_URL=<your webhook url>
CONFIG_ENDPOINT_URL=<your config endpoint url>
PORT=5000
```

### Running

```bash
pip install -r requirements.txt
python main.py
```

---

## Config Endpoint

Hosted on personal website. Allows runtime tuning without redeploying or editing code on the device.

### Response schema

```json
{
  "enabled": true,
  "lux_threshold": 300,
  "light_brightness": 60,
  "check_interval_seconds": 60,
  "hysteresis": 50
}
```

| Field | Type | Description |
|---|---|---|
| `enabled` | bool | Master toggle. When false, backend reads sensor but takes no action |
| `lux_threshold` | int | Lux level below which lights should activate |
| `light_brightness` | int | Target brightness percentage (0–100) sent to Google Home |
| `check_interval_seconds` | int | How frequently the backend evaluates the current lux reading |
| `hysteresis` | int | Dead band around threshold to prevent flickering |

The toggle is the primary user-facing control. Once thresholds are dialled in during initial setup, they are unlikely to need adjustment.

---

## Complete Parts List

| Item | Status | Est. Cost |
|---|---|---|
| ESP32 dev board (2-pack recommended) | Buy | ~$12–18 for 2 |
| BH1750 light sensor | Have (from Jetson project) | — |
| Galvanox USB-C wall charger (2-pack) | Buy | ~$24 |
| 22 AWG tinned stranded wire (spool, assorted colours) | Buy | ~$8–12 |
| Short USB-C cable or USB-C wire to hardwire | Buy | ~$5 |
| Small project enclosure or adhesive mount | Buy | ~$3–6 |

### Tools Required

| Tool | Notes |
|---|---|
| Soldering iron | Already owned (quality unit) |
| Automatic wire stripper (dial type) | Buy — game changer for thin gauge wire |
| Helping hands / PCB holder with magnifying glass + light | Buy — ~$10–12 with mag and LED |
| Solder wick | Already owned |
| Multimeter | Already owned |

---

## Future Extensions

This project lays the groundwork for a second automation system — upstairs fan control — using the same ESP32 ecosystem and Google Home integration. See `/fan-automation` for that project's README (TBD).

The config endpoint pattern and Google Home webhook integration are designed to be reused across both projects with minimal modification.

---

## Notes and Gotchas

- **Sensor placement is critical.** Mount the BH1750 where it reads outdoor ambient light, not interior. Pointing it toward a lamp defeats the purpose and creates a feedback loop.
- **Hysteresis is not optional.** Without it, lights will flicker annoyingly when clouds drift past. Start with a hysteresis value of 50 lux and tune from there.
- **Daytime-only enforcement.** Consider adding a sunrise/sunset check in the backend so the automation is only active during daylight hours. At night, lights should be managed by separate routines.
- **WiFi reliability.** ESP32 handles reconnects fine but add a watchdog timer in firmware to reboot if WiFi is lost for more than N minutes.
- **State persistence.** On backend restart, assume lights are off and let the next lux reading correct state. This avoids stale state bugs.

---

## Google Home Cloud-to-Cloud Integration — Lessons from Wake-on-LAN

The Google Home integration used here shares the same Cloud-to-cloud Smart Home infrastructure built during the Wake-on-LAN project. These are hard-won findings that apply directly.

### OAuth2 account linking
- Google **blocks `accounts.google.com` as the auth endpoint** in Smart Home account linking — you cannot use Google's own OAuth as the provider. You must run your own OAuth2 server.
- A minimal Lambda is sufficient: one `GET /auth` endpoint that immediately redirects back with a hardcoded auth code, and one `POST /token` endpoint that returns a hardcoded access token. No real auth UI is needed for a personal project.
- API Gateway sends the token request body **base64-encoded**. Check `event.isBase64Encoded` and decode with `Buffer.from(raw, 'base64').toString('utf8')` before parsing as `application/x-www-form-urlencoded`. Skipping this causes silent client_id mismatches that are very hard to diagnose.

### AWS Lambda
- **Node 20 has native `fetch`** — do not add `node-fetch` as a dependency. npm workspaces hoist it to the root `node_modules/` which doesn't get bundled in the Lambda zip, causing `ERR_MODULE_NOT_FOUND` at runtime.
- When deploying with npm workspaces, zip only the source files (`index.js`, `package.json`) rather than relying on `npm install` to produce a local `node_modules/`.

### Cloudflare Tunnel
- **Cloudflare's Bot Fight Mode blocks AWS Lambda outbound IPs** (returns HTTP 530 from the origin). Disable Bot Fight Mode in the Cloudflare dashboard under Security → Settings, or add a WAF bypass rule for the tunnel hostname.
- The `cloudflared` system service expects its config at `/etc/cloudflared/config.yml` — `sudo cloudflared service install` silently fails if the config is only in `~/.cloudflared/`. Copy both the config and credentials JSON to `/etc/cloudflared/` before installing the service.

### Google Home linking
- The new Cloud-to-cloud Developer Console does not use the old `[test]` prefix search. Find the integration under **Google Home app → Settings → Works with Google** (not the + → Add device flow).
- "Could not reach" during account linking is a generic error that can mean OAuth failure, fulfillment failure, or Cloudflare blocking — check CloudWatch logs on both Lambdas immediately after the attempt to identify the actual failure point.
