"""Deterministic warehouse/society map and a weighted, bidirectional road graph."""
from __future__ import annotations

from heapq import heappop, heappush
from math import hypot

BASE = "BASE"
METERS_PER_UNIT = 0.15

WAREHOUSES = [
    {"id": "W1", "name": "Electronics", "category": "electronics", "color": "#4e7bf2", "x": 160, "y": 290, "icon": "chip"},
    {"id": "W2", "name": "Kitchen appliances", "category": "kitchen", "color": "#ed9250", "x": 420, "y": 290, "icon": "kitchen"},
    {"id": "W3", "name": "Groceries", "category": "groceries", "color": "#269d78", "x": 160, "y": 470, "icon": "basket"},
    {"id": "W4", "name": "Pharmacy", "category": "pharmacy", "color": "#ba7ae2", "x": 420, "y": 470, "icon": "health"},
    {"id": "W5", "name": "Home essentials", "category": "home", "color": "#5488a2", "x": 160, "y": 650, "icon": "home"},
    {"id": "W6", "name": "Stationery", "category": "stationery", "color": "#d6a342", "x": 420, "y": 650, "icon": "book"},
]

PRODUCTS = [
    {"id": "speaker", "name": "Smart speaker", "category": "electronics", "warehouse": "W1", "icon": "speaker"},
    {"id": "headphones", "name": "Wireless headphones", "category": "electronics", "warehouse": "W1", "icon": "headphones"},
    {"id": "watch", "name": "Smart watch", "category": "electronics", "warehouse": "W1", "icon": "watch"},
    {"id": "mixer", "name": "Mixer grinder", "category": "kitchen", "warehouse": "W2", "icon": "mixer"},
    {"id": "kettle", "name": "Electric kettle", "category": "kitchen", "warehouse": "W2", "icon": "kettle"},
    {"id": "airfryer", "name": "Air fryer", "category": "kitchen", "warehouse": "W2", "icon": "airfryer"},
    {"id": "rice", "name": "Rice pack", "category": "groceries", "warehouse": "W3", "icon": "bag"},
    {"id": "fruit", "name": "Fruit basket", "category": "groceries", "warehouse": "W3", "icon": "fruit"},
    {"id": "milk", "name": "Milk pack", "category": "groceries", "warehouse": "W3", "icon": "milk"},
    {"id": "firstaid", "name": "First aid kit", "category": "pharmacy", "warehouse": "W4", "icon": "health"},
    {"id": "sanitizer", "name": "Hand sanitizer", "category": "pharmacy", "warehouse": "W4", "icon": "bottle"},
    {"id": "thermometer", "name": "Digital thermometer", "category": "pharmacy", "warehouse": "W4", "icon": "thermometer"},
    {"id": "lamp", "name": "Desk lamp", "category": "home", "warehouse": "W5", "icon": "lamp"},
    {"id": "cleaning", "name": "Cleaning kit", "category": "home", "warehouse": "W5", "icon": "bottle"},
    {"id": "storage", "name": "Storage box", "category": "home", "warehouse": "W5", "icon": "box"},
    {"id": "notebooks", "name": "Notebook set", "category": "stationery", "warehouse": "W6", "icon": "book"},
    {"id": "pens", "name": "Pen set", "category": "stationery", "warehouse": "W6", "icon": "pen"},
    {"id": "planner", "name": "Study planner", "category": "stationery", "warehouse": "W6", "icon": "book"},
]

HOUSES = []
for row, street_y in enumerate((290, 440, 590, 740)):
    for col, x in enumerate((710, 848, 986, 1124, 1262)):
        HOUSES.append({"id": f"H{row * 5 + col + 1}", "x": x, "y": street_y, "row": row, "col": col})


class RoadMap:
    """Intersections, house gates and warehouse loading gates are graph nodes.

    Edge costs use geometric length, so Dijkstra minimizes distance rather
    than the number of intersections. The map is a fictional simulation.
    """

    def __init__(self):
        self.nodes: dict[str, dict] = {}
        self.edges: list[tuple[str, str]] = []
        self.adjacency: dict[str, dict[str, float]] = {}
        for name, x, y in (
            (BASE, 85, 795), ("MAIN_W", 285, 795),
            ("MAIN_GATE", 645, 795), ("MAIN_E", 1360, 795),
            ("WH_A", 285, 290), ("WH_B", 285, 470),
            ("WH_C", 285, 650), ("BRIDGE", 560, 470),
            ("S_GATE", 645, 470),
        ):
            self.add_node(name, x, y)
        for w in WAREHOUSES:
            self.add_node(w["id"], w["x"], w["y"])
        for house in HOUSES:
            self.add_node(house["id"], house["x"], house["y"])
        self.chain((BASE, "MAIN_W", "MAIN_GATE", "MAIN_E"))
        self.chain(("WH_A", "WH_B", "WH_C", "MAIN_W"))
        for i, hub in enumerate(("WH_A", "WH_B", "WH_C")):
            self.connect(f"W{2*i+1}", hub)
            self.connect(hub, f"W{2*i+2}")
        self.chain(("W4", "BRIDGE", "S_GATE"))
        for row, y in enumerate((290, 440, 590, 740)):
            self.add_node(f"L{row}", 645, y)
            self.add_node(f"R{row}", 1360, y)
            self.chain([f"L{row}"] + [f"H{row*5+c+1}" for c in range(5)] + [f"R{row}"])
        self.chain(("L0", "L1", "S_GATE", "L2", "L3", "MAIN_GATE"))
        self.chain(("R0", "R1", "R2", "R3", "MAIN_E"))

    def add_node(self, name, x, y):
        self.nodes[name] = {"id": name, "x": x, "y": y}
        self.adjacency[name] = {}

    def connect(self, a, b):
        p, q = self.nodes[a], self.nodes[b]
        length = hypot(p["x"] - q["x"], p["y"] - q["y"])
        self.edges.append((a, b))
        self.adjacency[a][b] = length
        self.adjacency[b][a] = length

    def chain(self, nodes):
        for a, b in zip(nodes, nodes[1:]):
            self.connect(a, b)

    def shortest_path(self, origin: str, destination: str) -> list[str]:
        if origin not in self.nodes or destination not in self.nodes:
            raise ValueError("Unknown location.")
        frontier = [(0.0, origin)]
        distances = {origin: 0.0}
        previous = {}
        while frontier:
            distance, node = heappop(frontier)
            if distance > distances[node]:
                continue
            if node == destination:
                route = [destination]
                while route[-1] != origin:
                    route.append(previous[route[-1]])
                return list(reversed(route))
            for neighbor, length in self.adjacency[node].items():
                new_distance = distance + length
                if new_distance < distances.get(neighbor, float("inf")):
                    distances[neighbor] = new_distance
                    previous[neighbor] = node
                    heappush(frontier, (new_distance, neighbor))
        raise ValueError(f"No road route from {origin} to {destination}.")

    def public(self):
        return {
            "width": 1440, "height": 880, "base": BASE,
            "nodes": self.nodes,
            "edges": [{"from": a, "to": b} for a, b in self.edges],
            "warehouses": WAREHOUSES, "houses": HOUSES,
            "products": PRODUCTS, "metersPerUnit": METERS_PER_UNIT,
        }
