import threading
import time
from flask import Flask, request, jsonify
from automation import AutomationLoop

app = Flask(__name__)

shared_state: dict = {"latest_lux": None, "latest_timestamp": None}
state_lock = threading.Lock()

automation = AutomationLoop(shared_state, state_lock)


@app.route("/reading", methods=["POST"])
def receive_reading():
    data = request.get_json(silent=True)
    if not data or "lux" not in data:
        return jsonify({"error": "missing lux field"}), 400

    lux = float(data["lux"])
    ts = data.get("timestamp", time.time())

    with state_lock:
        shared_state["latest_lux"] = lux
        shared_state["latest_timestamp"] = ts

    return jsonify({"ok": True}), 200


@app.route("/status", methods=["GET"])
def status():
    with state_lock:
        return jsonify({
            "latest_lux": shared_state["latest_lux"],
            "latest_timestamp": shared_state["latest_timestamp"],
            "light_state": automation._light_state,
        })
