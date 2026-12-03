"""CargoBot: a local Flask STRIPS logistics planning demonstration."""
from __future__ import annotations

import os
import uuid
import threading
import webbrowser

from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from planner import GoalStackPlanner, PlanningError
from world import HOUSES, PRODUCTS, RoadMap

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
world = RoadMap()
items = {item["id"]: item for item in PRODUCTS}
house_ids = {house["id"] for house in HOUSES}


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/world")
def world_data():
    return jsonify(world.public())


@app.post("/api/plan")
def create_plan():
    if not request.is_json:
        return jsonify(error="Send the order as JSON."), 415
    data = request.get_json()
    if not isinstance(data, dict):
        return jsonify(error="The order must be a JSON object."), 400
    product_id, house = data.get("product"), data.get("house")
    if not isinstance(product_id, str) or product_id not in items:
        return jsonify(error="Choose a product from the catalogue."), 400
    if not isinstance(house, str) or house not in house_ids:
        return jsonify(error="Choose a house from H1 to H20."), 400
    try:
        result = GoalStackPlanner(world, items[product_id], house).solve()
    except PlanningError as error:
        return jsonify(error=str(error)), 422
    result.update({"id": "CB-" + uuid.uuid4().hex[:6].upper(),
        "product": items[product_id], "house": house, "origin": "BASE"})
    return jsonify(result)


@app.errorhandler(HTTPException)
def http_error(error):
    if request.path.startswith("/api/"):
        return jsonify(error=error.description), error.code
    return error


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    url = f"http://127.0.0.1:{port}"
    print(f"\nCargoBot is ready at {url}\nKeep this window open. Press Ctrl+C to stop.\n")
    if os.environ.get("CARGOBOT_NO_BROWSER") != "1":
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False)
