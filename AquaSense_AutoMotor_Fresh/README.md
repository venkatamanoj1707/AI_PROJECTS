# AquaSense — Automatic Water Tank Motor Controller

Fresh no-database Flask project.

## Main behavior

1. The tank starts around 25%.
2. Water level slowly decreases to simulate household water usage.
3. When water reaches 20% or below, the motor automatically turns ON.
4. While the motor is ON, the water level rises.
5. The animated tank water rises at the same time.
6. When the tank reaches 100%, the motor automatically turns OFF.
7. The cycle repeats.

## Run

```powershell
py -m pip install -r requirements.txt
py app.py
```

Open:

http://127.0.0.1:5000

## Important

This is a software simulation. It does not physically control a real motor. A physical version would need a water-level sensor, microcontroller, properly rated relay/contactor, motor protection, and safe electrical installation.
