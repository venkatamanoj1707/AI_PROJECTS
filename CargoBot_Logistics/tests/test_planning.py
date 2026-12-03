"""Meaningful domain checks: all destinations/categories, effects and failures."""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import app
from planner import Action, GoalStackPlanner, PlanningError, fact_text
from world import BASE, HOUSES, PRODUCTS, RoadMap


class PlanningTests(unittest.TestCase):
    def test_all_products_all_twenty_houses(self):
        world = RoadMap()
        for item in PRODUCTS:
            for house in HOUSES:
                with self.subTest(item=item["id"], house=house["id"]):
                    planner = GoalStackPlanner(world, item, house["id"])
                    plan = planner.solve()
                    # Replay the PUBLIC action representation independently.
                    facts = {fact_text(f) for f in planner.initial}
                    position = BASE
                    carrying = False
                    phases = []
                    for action in plan["actions"]:
                        self.assertTrue(set(action["preconditions"]).issubset(facts))
                        facts = (facts - set(action["deleteEffects"])) | set(action["addEffects"])
                        if not phases or phases[-1] != action["phase"]:
                            phases.append(action["phase"])
                        if action["kind"] == "move":
                            self.assertEqual(action["from"], position)
                            self.assertIn(action["to"], world.adjacency[position])
                            position = action["to"]
                        elif action["kind"] == "pick":
                            self.assertEqual(position, item["warehouse"])
                            self.assertFalse(carrying)
                            carrying = True
                        else:
                            self.assertEqual(action["kind"], "deliver")
                            self.assertEqual(position, house["id"])
                            self.assertTrue(carrying)
                            carrying = False
                        self.assertEqual(sum(f.startswith("RobotAt(") for f in facts), 1)
                        self.assertEqual("HandEmpty(robot)" in facts, not carrying)
                    self.assertEqual(phases, ["warehouse", "pickup", "delivery", "handoff", "return"])
                    self.assertEqual(position, BASE)
                    self.assertTrue(set(plan["goals"]).issubset(facts))
                    self.assertEqual(set(plan["finalState"]), {f for f in facts if not f.startswith("Road(")})
                    self.assertEqual(sum(a["kind"] == "pick" for a in plan["actions"]), 1)
                    self.assertEqual(sum(a["kind"] == "deliver" for a in plan["actions"]), 1)
                    for route in plan["routes"]:
                        expected_start = {"warehouse": BASE, "delivery": item["warehouse"], "return": house["id"]}[route["phase"]]
                        expected_end = {"warehouse": item["warehouse"], "delivery": house["id"], "return": BASE}[route["phase"]]
                        self.assertEqual(route["nodes"], world.shortest_path(expected_start, expected_end))

    def test_dijkstra_uses_distance_not_edge_count(self):
        world = RoadMap()
        world.nodes = {}; world.edges = []; world.adjacency = {}
        for name, x, y in (("A",0,0),("B",0,100),("C",3,0),("D",6,0),("E",10,0)):
            world.add_node(name,x,y)
        world.chain(("A","B","E"))  # Two edges, but a very long detour.
        world.chain(("A","C","D","E"))  # Three edges, only ten units.
        self.assertEqual(world.shortest_path("A","E"),["A","C","D","E"])
        self.assertEqual(world.shortest_path("A","A"),["A"])

    def test_unreachable_delivery_returns_planning_error(self):
        world = RoadMap()
        for neighbor in list(world.adjacency["H20"]):
            del world.adjacency[neighbor]["H20"]
        world.adjacency["H20"] = {}
        with self.assertRaisesRegex(PlanningError,"No road route"):
            GoalStackPlanner(world,PRODUCTS[0],"H20").solve()

    def test_action_rejects_missing_precondition(self):
        action = Action("Move",("BASE","W1"),(("RobotAt","BASE"),("Road","BASE","W1")),
            frozenset({("RobotAt","W1")}),frozenset({("RobotAt","BASE")}))
        with self.assertRaisesRegex(PlanningError,"missing"):
            action.apply({("RobotAt","BASE"),("HandEmpty","robot")})


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_and_map(self):
        self.assertEqual(self.client.get("/").status_code,200)
        world = self.client.get("/api/world").get_json()
        self.assertEqual(len(world["houses"]),20)
        self.assertEqual(len(world["warehouses"]),6)
        self.assertEqual(len(world["products"]),18)

    def test_valid_order(self):
        response = self.client.post("/api/plan",json={"product":"kettle","house":"H20"})
        self.assertEqual(response.status_code,200)
        data = response.get_json()
        self.assertEqual(data["product"]["warehouse"],"W2")
        self.assertIn("Delivered(kettle, H20)",data["finalState"])
        self.assertIn("RobotAt(BASE)",data["finalState"])

    def test_invalid_requests(self):
        for payload in ({},{"product":"bad","house":"H1"},{"product":"speaker","house":"H21"},
            {"product":[],"house":"H1"},{"product":"speaker","house":{}},[],None):
            with self.subTest(payload=payload):
                response = self.client.post("/api/plan",data=__import__("json").dumps(payload),content_type="application/json")
                self.assertEqual(response.status_code,400)
                self.assertIn("error",response.get_json())
        self.assertEqual(self.client.post("/api/plan",data="hello").status_code,415)
        response = self.client.post("/api/plan",data="{",content_type="application/json")
        self.assertEqual(response.status_code,400)
        self.assertIn("error",response.get_json())


if __name__ == "__main__":
    unittest.main()
