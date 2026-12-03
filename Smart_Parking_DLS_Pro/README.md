# Smart Parking Monitor — DLS Pro

A futuristic Flask web dashboard for a smart parking facility.

## Core algorithm
Depth-Limited Search (DLS) searches the parking graph only up to the user-selected depth limit and returns an available slot.

## Features
- Futuristic dark dashboard
- Animated 3D parking structure using Three.js
- Live occupancy monitoring
- Capacity thresholds
- Multi-floor slot map
- DLS slot search
- Search depth / nodes explored metrics
- Search path visualization
- Simulated vehicle entry/exit
- SQLite persistence
- Responsive UI

## Run
1. Create a virtual environment:
   `python -m venv venv`
2. Activate it:
   Windows: `venv\Scripts\activate`
3. Install:
   `pip install -r requirements.txt`
4. Run:
   `python app.py`
5. Open:
   `http://127.0.0.1:5000`

Three.js is loaded from a CDN, so the 3D scene needs internet access in the browser.
