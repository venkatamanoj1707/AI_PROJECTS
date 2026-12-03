import sqlite3
from datetime import datetime
from pathlib import Path

DB = Path(__file__).with_name("parking.db")

def conn():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = conn()
    c.execute("""
        CREATE TABLE IF NOT EXISTS slots (
            id TEXT PRIMARY KEY,
            floor INTEGER NOT NULL,
            section TEXT NOT NULL,
            slot_no INTEGER NOT NULL,
            status TEXT NOT NULL,
            type TEXT NOT NULL
        )
    """)
    c.execute("""
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            occupied INTEGER NOT NULL,
            available INTEGER NOT NULL,
            reserved INTEGER NOT NULL,
            charging INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    if c.execute("SELECT COUNT(*) FROM slots").fetchone()[0] == 0:
        rows = []
        for floor in range(1, 4):
            for section in ["A", "B"]:
                for n in range(1, 5):
                    slot_id = f"F{floor}-{section}-{n}"
                    status = "occupied" if (floor + n) % 4 == 0 else "available"
                    slot_type = "charging" if n == 4 else ("reserved" if n == 1 else "normal")
                    rows.append((slot_id, floor, section, n, status, slot_type))
        c.executemany(
            "INSERT INTO slots VALUES (?, ?, ?, ?, ?, ?)", rows
        )

    snapshot(c)
    c.commit()
    c.close()

def get_slots():
    c = conn()
    rows = [dict(r) for r in c.execute("SELECT * FROM slots ORDER BY floor, section, slot_no")]
    c.close()
    return rows

def set_slot_status(slot_id, status):
    c = conn()
    c.execute("UPDATE slots SET status=? WHERE id=?", (status, slot_id))
    snapshot(c)
    c.commit()
    c.close()

def snapshot(c):
    r = c.execute("""
        SELECT
        SUM(status='occupied') occupied,
        SUM(status='available') available,
        SUM(status='reserved') reserved,
        SUM(status='charging') charging
        FROM slots
    """).fetchone()
    c.execute("""
        INSERT INTO history(occupied, available, reserved, charging, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (r["occupied"] or 0, r["available"] or 0, r["reserved"] or 0,
          r["charging"] or 0, datetime.now().strftime("%H:%M:%S")))

def get_stats():
    c = conn()
    r = c.execute("""
        SELECT
        COUNT(*) total,
        SUM(status='occupied') occupied,
        SUM(status='available') available,
        SUM(status='reserved') reserved,
        SUM(status='charging') charging
        FROM slots
    """).fetchone()
    c.close()
    total = r["total"] or 0
    occupied = r["occupied"] or 0
    occupancy = round((occupied / total) * 100, 1) if total else 0
    if occupancy >= 100:
        status = "FULL"
    elif occupancy >= 90:
        status = "CRITICAL"
    elif occupancy >= 75:
        status = "WARNING"
    else:
        status = "NORMAL"
    return {
        "total": total, "occupied": occupied, "available": r["available"] or 0,
        "reserved": r["reserved"] or 0, "charging": r["charging"] or 0,
        "occupancy": occupancy, "status": status
    }

def get_history():
    c = conn()
    rows = [dict(r) for r in c.execute(
        "SELECT * FROM history ORDER BY id DESC LIMIT 20"
    )]
    c.close()
    return list(reversed(rows))
