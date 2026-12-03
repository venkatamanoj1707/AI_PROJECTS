# CargoBot — STRIPS robot logistics planner

A complete Python Flask practical project. A customer selects an item and a
house, then watches one robot travel from its charging base to the correct
warehouse, collect the package, deliver it, and return to the same base.

## Start on Windows

Extract the **entire ZIP**, open `CargoBot_Logistics`, and double-click
**START_WINDOWS.bat**. The browser opens at **http://127.0.0.1:5000**.

For VS Code / PowerShell, open the folder that contains `app.py` and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

No PowerShell activation is necessary. Python 3.10+ is recommended. Only
Flask is installed; the planner uses Python's standard library. Internet
is needed to install dependencies the first time, then the app runs offline.
There are no database, machine learning package, API key, or Node.js requirements.

On Linux / macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python app.py
```

## What is included

- **Two visible blocks**: a six-warehouse district and a society with **H1–H20**.
- Warehouse categories: electronics, kitchen appliances, groceries,
  pharmacy, home essentials, and stationery; 18 example products.
- Clickable warehouse/category and house selection.
- A Python **STRIPS goal-stack planner** with real preconditions, add effects,
  delete effects, ordered subgoals, state invariants, and final-goal validation.
- **Dijkstra routing** on weighted road edges. The robot follows roads and
  loading gates; it never travels directly through buildings.
- Smooth SVG robot movement, an attached package after pickup, a visible
  handoff at the house, a delivered badge, and a return to the origin.
- Pause/resume, 0.5×/1×/2×/4× speed, map zoom, expanded map, and replay.
- A five-stage customer timeline, planned distance, and progress indicator.
- A STRIPS panel with the actual generated operators, goals, symbolic state,
  effect lists, and goal-stack snapshots / regression trace.
- Responsive layouts and keyboard selection. Reduced-motion preferences
  start playback paused; Resume explicitly starts the movement.
- No downloaded images or fonts, so the UI does not depend on external CDNs.

## Practical aim

Implement a simple logistics planning problem using STRIPS / goal-stack
planning. Show an executable order-delivery plan and animate its execution.

## STRIPS representation

Dynamic facts are sets of positive grounded predicates:

```text
RobotAt(BASE)
ItemAt(kettle, W2)
HandEmpty(robot)
CustomerAt(H12)
```

Static `Road(A, B)` facts describe the map. Roads are bidirectional, so both
`Road(A, B)` and `Road(B, A)` exist.

The order's final conjunction is:

```text
Delivered(kettle, H12) AND RobotAt(BASE) AND HandEmpty(robot)
```

| Operator | Preconditions | Add effects | Delete effects |
|---|---|---|---|
| Move(A, B) | RobotAt(A), Road(A, B) | RobotAt(B) | RobotAt(A) |
| Pick(item, W) | RobotAt(W), ItemAt(item, W), HandEmpty(robot) | Carrying(item) | ItemAt(item, W), HandEmpty(robot) |
| Deliver(item, H) | Carrying(item), RobotAt(H), CustomerAt(H) | Delivered(item, H), HandEmpty(robot) | Carrying(item) |

An action changes the state using:

```text
new_state = (current_state - delete_effects) | add_effects
```

The robot always occupies exactly one location. It either carries one item
or has an empty hand. Every action checks its preconditions before applying
effects, and the final plan is replayed from its initial state to verify it.

## How the goal stack produces the journey

1. Push the final conjunction. Process delivery before return-to-base.
2. `Delivered(item, H)` selects `Deliver(item, H)`.
3. Deliver's carrying goal selects `Pick(item, W)`.
4. Pick requires the robot at W. For `RobotAt(target)`, Dijkstra selects the
   last edge of a shortest road path; the stack regresses into reaching that
   edge's origin. This recursively produces the individual Move actions.
5. Once pickup preconditions are true, execute Pick and add Carrying.
6. Achieve `RobotAt(H)` along connected roads, then execute Deliver.
7. The final `RobotAt(BASE)` goal is checked after delivery. It generates
   the return route even though that goal was true initially.
8. Recheck the entire final conjunction. Success requires delivery,
   an empty hand, and the robot back at BASE.

Conjunction frames push **all** ordered goals, including currently satisfied
ones, and recheck the conjunction afterwards. This avoids incorrectly
skipping the return because the robot initially was at BASE.

The backend generates the action sequence from goals and operators. The
frontend animates the returned sequence rather than inventing its own plan.
The goal-stack panel shows the saved planning snapshot for the action being
animated; the server is not continuously replanning while the robot moves.

### Scope and assumptions

This is a **domain-specific educational goal-stack planner**, not a complete
general-purpose STRIPS solver. Preconditions are ordered for a single-item
delivery domain. Dijkstra guides movement operator selection and minimizes
the distance of each travel leg; it is separate from symbolic task planning.
Dijkstra runs in `O((V + E) log V)` time for one road search. The goal-stack
planner performs several searches and records stack snapshots, so its total
cost is greater than one route search.

The app is a **simulation**: the map, products, distances, and society are
fictional. Map coordinates convert to illustrative meters using a fixed
scale. One order carries one item; the next order starts after the return.
Inventory and delivery history are not stored between orders. Flask creates
and validates the plan before playback; the browser displays its execution.
No physical robot, real checkout, GPS, or external logistics service is used.

## Files

```text
CargoBot_Logistics/
  app.py                 Flask routes and launcher
  world.py               Warehouses, products, houses, weighted road graph
  planner.py             STRIPS operators and goal-stack planner
  requirements.txt       Flask dependency
  START_WINDOWS.bat      One-click Windows setup and start
  START_HERE.txt         Simple run instructions / troubleshooting
  README.md              Practical explanation
  templates/index.html   Customer interface and planner dialog
  static/style.css       Responsive styles and small CSS animations
  static/app.js          Map, order controls and animation playback
  static/favicon.svg     App icon
  tests/test_planning.py  Planner and API checks
```

## API

- `GET /` — customer interface.
- `GET /api/world` — map, road graph, catalogue, warehouses and houses.
- `POST /api/plan` — JSON such as `{"product":"kettle","house":"H12"}`;
  returns an executable plan, state/effect lists, routes and stack trace.
  Invalid orders receive a JSON error; unreachable goals receive HTTP 422.

Run checks with:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests replay all **18 products × 20 houses = 360 deliveries**. They verify
warehouse choice, pickup-before-delivery, legal road moves, state effects,
shortest travel legs, capacity, return-to-origin, all final goals, unreachable
destinations, and invalid API requests.

If port 5000 is occupied, set `$env:PORT = "5001"` in PowerShell, run the app,
and open `http://127.0.0.1:5001`. Keep the server window open while using it.

## References

- Flask official installation: https://flask.palletsprojects.com/en/stable/installation/
- AIMA planning chapter (STRIPS): https://aima.cs.berkeley.edu/newchap11.pdf
- Stanford's STRIPS action representation: https://www-formal.stanford.edu/jmc/strips/strips.html

These references explain the framework and action representation; this
project's map, planner implementation and UI are written specifically for
this logistics requirement.
