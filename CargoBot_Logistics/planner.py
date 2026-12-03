"""STRIPS goal-stack planning for one robot carrying one customer order.

The domain has grounded Move, Pick and Deliver operators. A stack contains
goals, goal conjunctions and operators. Missing goals regress into an
operator and its ordered preconditions; applicable operators update the
symbolic state using (state - delete_effects) | add_effects.

Dijkstra is a domain-specific operator-selection heuristic for RobotAt:
it selects the final road edge of a shortest path to the requested place.
The stack then recursively achieves that operator's predecessor location.
The delivery/pickup/return sequence is derived from goals and preconditions,
not supplied as a fixed animation or list of waypoints.

This is a domain-specific educational planner, not a complete solver for
arbitrary STRIPS domains with interacting goals and unrestricted search.
"""
from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

from world import BASE, METERS_PER_UNIT, RoadMap

Fact = tuple[str, ...]


def fact_text(fact: Fact) -> str:
    return f"{fact[0]}({', '.join(fact[1:])})"


class PlanningError(ValueError):
    pass


@dataclass(frozen=True)
class Action:
    name: str
    args: tuple[str, ...]
    preconditions: tuple[Fact, ...]
    add: frozenset[Fact]
    delete: frozenset[Fact]

    @property
    def label(self):
        return f"{self.name}({', '.join(self.args)})"

    def apply(self, state: set[Fact]) -> set[Fact]:
        missing = set(self.preconditions) - state
        if missing:
            raise PlanningError(f"{self.label}: missing {', '.join(map(fact_text, missing))}")
        result = (state - self.delete) | self.add
        check_invariants(result)
        return result

    def public(self):
        return {
            "operator": self.label, "kind": self.name.lower(),
            "preconditions": [fact_text(f) for f in self.preconditions],
            "addEffects": sorted(map(fact_text, self.add)),
            "deleteEffects": sorted(map(fact_text, self.delete)),
        }


@dataclass(frozen=True)
class Goals:
    facts: tuple[Fact, ...]
    label: str = "Goals"


def check_invariants(state):
    locations = [f for f in state if f[0] == "RobotAt"]
    carried = [f for f in state if f[0] == "Carrying"]
    if len(locations) != 1:
        raise PlanningError("The robot must occupy exactly one location.")
    if len(carried) > 1 or (("HandEmpty", "robot") in state) == bool(carried):
        raise PlanningError("The robot carries one item or has an empty hand.")


class GoalStackPlanner:
    def __init__(self, road_map: RoadMap, item: dict, house: str):
        self.world = road_map
        self.item = item["id"]
        self.warehouse = item["warehouse"]
        self.house = house
        self.static = {("Road", a, b) for a, neighbors in road_map.adjacency.items() for b in neighbors}
        self.initial = self.static | {
            ("RobotAt", BASE), ("ItemAt", self.item, self.warehouse),
            ("HandEmpty", "robot"), ("CustomerAt", house),
        }
        # Ordered goals are all rechecked, even if true in the initial state.
        # Return-to-base must be checked AFTER delivery, because delivery moves
        # the robot and deletes the initially true RobotAt(BASE) fact.
        self.goals = (("Delivered", self.item, house), ("RobotAt", BASE), ("HandEmpty", "robot"))
        self.trace = []

    def choose_operator(self, goal: Fact, state: set[Fact]) -> Action:
        if goal[0] == "Delivered" and goal == self.goals[0]:
            return Action("Deliver", (self.item, self.house),
                (("Carrying", self.item), ("RobotAt", self.house), ("CustomerAt", self.house)),
                frozenset({goal, ("HandEmpty", "robot")}),
                frozenset({("Carrying", self.item)}))
        if goal == ("Carrying", self.item):
            return Action("Pick", (self.item, self.warehouse),
                (("RobotAt", self.warehouse), ("ItemAt", self.item, self.warehouse), ("HandEmpty", "robot")),
                frozenset({goal}),
                frozenset({("ItemAt", self.item, self.warehouse), ("HandEmpty", "robot")}))
        if goal[0] == "RobotAt":
            current = next(f[1] for f in state if f[0] == "RobotAt")
            try:
                path = self.world.shortest_path(current, goal[1])
            except ValueError as error:
                raise PlanningError(str(error)) from error
            if len(path) < 2:
                raise PlanningError("An already satisfied movement goal was selected.")
            origin, destination = path[-2:]
            return Action("Move", (origin, destination),
                (("RobotAt", origin), ("Road", origin, destination)),
                frozenset({("RobotAt", destination)}),
                frozenset({("RobotAt", origin)}))
        raise PlanningError(f"No operator can achieve {fact_text(goal)}.")

    def dynamic_facts(self, state):
        return sorted(fact_text(f) for f in state if f[0] != "Road")

    @staticmethod
    def frame_text(frame):
        if isinstance(frame, Action):
            return frame.label
        if isinstance(frame, Goals):
            return frame.label + ": " + " AND ".join(map(fact_text, frame.facts))
        return fact_text(frame)

    def stack_view(self, stack):
        # Top first, so students can follow the next goal/operator.
        return [self.frame_text(frame) for frame in reversed(stack)]

    def solve(self):
        started = perf_counter()
        state = set(self.initial)
        stack = [Goals(self.goals, "Final goals")]
        actions = []
        executable = []
        check_invariants(state)
        for _ in range(10000):
            if not stack:
                break
            frame = stack.pop()
            if isinstance(frame, Goals):
                if all(f in state for f in frame.facts):
                    continue
                stack.append(frame)  # Recheck the whole conjunction afterwards.
                # Push ALL goals, not only goals currently missing: a later
                # action may invalidate a goal that is currently satisfied.
                stack.extend(reversed(frame.facts))
            elif isinstance(frame, Action):
                before = self.dynamic_facts(state)
                snapshot = [frame.label] + self.stack_view(stack)
                state = frame.apply(state)
                public = frame.public()
                public.update({"index": len(actions), "stateBefore": before,
                    "stateAfter": self.dynamic_facts(state), "stack": snapshot})
                delivered = self.goals[0] in state
                carrying = ("Carrying", self.item) in state
                if frame.name == "Move":
                    origin, destination = frame.args
                    distance = self.world.adjacency[origin][destination]
                    phase = "return" if delivered else ("delivery" if carrying else "warehouse")
                    public.update({"from": origin, "to": destination,
                        "distance": round(distance * METERS_PER_UNIT, 3),
                        "duration": round(distance / 110 * 1000), "phase": phase})
                else:
                    location = self.warehouse if frame.name == "Pick" else self.house
                    public.update({"from": location, "to": location, "distance": 0,
                        "duration": 1600, "phase": "pickup" if frame.name == "Pick" else "handoff"})
                actions.append(public)
                executable.append(frame)
                self.trace.append({"event": "apply", "text": frame.label,
                    "actionIndex": public["index"], "stack": snapshot})
            elif frame not in state:
                operator = self.choose_operator(frame, state)
                stack.extend((frame, operator, Goals(operator.preconditions, "Preconditions")))
                self.trace.append({"event": "regress", "text": f"To achieve {fact_text(frame)}, choose {operator.label}",
                    "goal": fact_text(frame), "operator": operator.label, "stack": self.stack_view(stack)})
        else:
            raise PlanningError("Planner iteration limit reached.")
        if not all(goal in state for goal in self.goals):
            raise PlanningError("The generated plan does not satisfy every final goal.")
        # Replay from scratch to independently validate each executable step.
        verified = set(self.initial)
        for action in executable:
            verified = action.apply(verified)
        if not set(self.goals).issubset(verified):
            raise PlanningError("Final-goal replay failed.")
        routes = []
        for phase in ("warehouse", "delivery", "return"):
            movement = [a for a in actions if a["phase"] == phase]
            nodes = ([movement[0]["from"]] + [a["to"] for a in movement]) if movement else []
            routes.append({"phase": phase, "nodes": nodes,
                "distance": round(sum(a["distance"] for a in movement), 1)})
        return {
            "actions": actions, "routes": routes, "plannerTrace": self.trace,
            "initialState": self.dynamic_facts(self.initial),
            "finalState": self.dynamic_facts(state), "goals": list(map(fact_text, self.goals)),
            "staticFactCount": len(self.static),
            "metrics": {"distance": round(sum(a["distance"] for a in actions), 1),
                "duration": sum(a["duration"] for a in actions), "actionCount": len(actions),
                "planningMs": round((perf_counter() - started) * 1000, 2)},
            "goalSatisfied": True,
        }
