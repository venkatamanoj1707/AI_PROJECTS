from flask import Flask, render_template, jsonify, request
import threading
import time

app = Flask(__name__)

# -----------------------------
# WATER TANK SIMULATION SETTINGS
# -----------------------------
TANK_CAPACITY = 1000          # litres
LOW_LIMIT = 20                # motor starts below 20%
full_limit = 100               # customer-configurable motor stop level

water_level = 00.0            # starting percentage
motor_on = False
auto_mode = True

lock = threading.Lock()


def water_controller():
    """
    Background simulation:
    - If water is LOW, motor automatically turns ON.
    - While motor is ON, water level increases.
    - When the configured level is reached, the motor turns OFF.
    - When motor is OFF, water slowly decreases to demonstrate
      the automatic restart feature.
    """
    global water_level, motor_on

    while True:
        with lock:
            if water_level >= full_limit:
                water_level = full_limit
                motor_on = False

            if auto_mode:
                # LOW WATER -> MOTOR ON
                if water_level <= LOW_LIMIT:
                    motor_on = True

                # Fill tank while motor is running
                if motor_on:
                    water_level = min(full_limit, water_level + 1.0)
                    if water_level >= full_limit:
                        motor_on = False

                # Simulated household usage when motor is off.
                # This makes the demo repeat automatically.
                elif water_level > LOW_LIMIT:
                    water_level -= 0.02

        time.sleep(25)


@app.route("/")
def home():
    return render_template(
        "index.html",
        low_limit=LOW_LIMIT,
        full_limit=full_limit
    )


@app.get("/api/status")
def status():
    with lock:
        return jsonify({
            "water_level": round(water_level, 1),
            "litres": round(TANK_CAPACITY * water_level / 100, 1),
            "capacity": TANK_CAPACITY,
            "motor_on": motor_on,
            "auto_mode": auto_mode,
            "low_limit": LOW_LIMIT,
            "full_limit": full_limit
        })


@app.post("/api/reset")
def reset():
    global water_level, motor_on
    with lock:
        water_level = 25.0
        motor_on = False
    return status()


@app.post("/api/motor")
def manual_motor():
    global motor_on, auto_mode
    with lock:
        auto_mode = False
        motor_on = not motor_on
    return status()


@app.post("/api/auto")
def enable_auto():
    global auto_mode
    with lock:
        auto_mode = True
    return status()


@app.post("/api/limit")
def set_limit():
    global full_limit, motor_on
    payload = request.get_json(silent=True) or {}
    try:
        requested_limit = int(payload.get("full_limit"))
    except (TypeError, ValueError):
        return jsonify({"error": "Enter a whole-number fill limit."}), 400

    if not LOW_LIMIT < requested_limit <= 100:
        return jsonify({
            "error": f"Fill limit must be between {LOW_LIMIT + 1}% and 100%."
        }), 400

    with lock:
        full_limit = requested_limit
        if water_level >= full_limit:
            motor_on = False
    return status()


# Start the simulation thread only once for the Flask process.
thread = threading.Thread(target=water_controller, daemon=True)
thread.start()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000, use_reloader=False)
