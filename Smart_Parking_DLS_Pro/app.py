from flask import Flask, render_template, request, jsonify
from database import init_db, get_slots, set_slot_status, get_stats, get_history
from dls import depth_limited_search
import random, time

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

init_db()

@app.route("/")
def dashboard():
    return render_template("index.html")

@app.route("/api/dashboard")
def dashboard_api():
    return jsonify({
        "stats": get_stats(),
        "slots": get_slots(),
        "history": get_history()
    })

@app.post("/api/slot/<slot_id>/toggle")
def toggle_slot(slot_id):
    slots = get_slots()
    slot = next((s for s in slots if s["id"] == slot_id), None)
    if not slot:
        return jsonify({"error": "Slot not found"}), 404
    new_status = "available" if slot["status"] == "occupied" else "occupied"
    set_slot_status(slot_id, new_status)
    return jsonify({"ok": True, "slot": slot_id, "status": new_status})

@app.post("/api/slot/<slot_id>/set")
def set_slot(slot_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in {"available", "occupied", "reserved", "charging"}:
        return jsonify({"error": "Invalid status"}), 400
    set_slot_status(slot_id, status)
    return jsonify({"ok": True})

@app.post("/api/search")
def search():
    data = request.get_json(silent=True) or {}
    start = data.get("start", "ENTRANCE")
    depth_limit = int(data.get("depth_limit", 3))
    preferred = data.get("preferred", "any")

    slots = get_slots()
    available = {
        s["id"] for s in slots
        if s["status"] == "available" and
        (preferred == "any" or s["type"] == preferred)
    }

    graph = build_graph()
    result = depth_limited_search(graph, start, available, depth_limit)

    return jsonify(result)

def build_graph():
    # Multi-floor parking graph. Each section branches into slots.
    graph = {"ENTRANCE": ["F1-A", "F1-B", "F2-A", "F2-B"]}
    for floor in range(1, 4):
        for section in ["A", "B"]:
            section_id = f"F{floor}-{section}"
            slots = [f"{section_id}-{i}" for i in range(1, 5)]
            graph[section_id] = slots

    # Optional internal links make the layout a graph rather than a simple tree.
    graph["F1-A"] += ["F1-B"]
    graph["F1-B"] += ["F2-A"]
    graph["F2-A"] += ["F2-B"]
    graph["F2-B"] += ["F3-A"]
    graph["F3-A"] += ["F3-B"]
    return graph

@app.post("/api/simulate")
def simulate():
    slots = get_slots()
    available = [s for s in slots if s["status"] == "available"]
    if available:
        chosen = random.choice(available)
        set_slot_status(chosen["id"], "occupied")
        action = f"{chosen['id']} occupied"
    else:
        occupied = [s for s in slots if s["status"] == "occupied"]
        if occupied:
            chosen = random.choice(occupied)
            set_slot_status(chosen["id"], "available")
            action = f"{chosen['id']} released"
        else:
            action = "No slot changed"
    return jsonify({"ok": True, "action": action})

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
