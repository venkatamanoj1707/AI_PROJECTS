"""SQLite database helpers and schema creation."""
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    isbn TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    author TEXT NOT NULL,
    category TEXT NOT NULL,
    total_copies INTEGER NOT NULL CHECK(total_copies >= 1),
    available_copies INTEGER NOT NULL CHECK(available_copies >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS members (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    phone TEXT NOT NULL,
    department TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_id INTEGER NOT NULL REFERENCES books(id),
    member_id INTEGER NOT NULL REFERENCES members(id),
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_books_title ON books(title);
CREATE INDEX IF NOT EXISTS idx_members_name ON members(name);
CREATE INDEX IF NOT EXISTS idx_loans_return_date ON loans(return_date);
"""


def get_db():
    if "db" not in g:
        db_path = Path(current_app.config["DATABASE"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()
    if current_app.config.get("SEED_DEMO_DATA"):
        seed_demo_data(db)


def seed_demo_data(db):
    if db.execute("SELECT COUNT(*) FROM books").fetchone()[0] > 0:
        return

    books = [
        ("9780132350884", "Clean Code", "Robert C. Martin", "Software Engineering", 5, 5),
        ("9780201616224", "The Pragmatic Programmer", "Andrew Hunt", "Software Engineering", 4, 4),
        ("9780262033848", "Introduction to Algorithms", "Thomas H. Cormen", "Computer Science", 3, 3),
        ("9780131103627", "The C Programming Language", "Brian W. Kernighan", "Programming", 4, 4),
        ("9781491950296", "Fluent Python", "Luciano Ramalho", "Programming", 3, 3),
        ("9780596007126", "Head First Design Patterns", "Eric Freeman", "Software Engineering", 2, 2),
        ("9780321125217", "Domain-Driven Design", "Eric Evans", "Software Design", 2, 2),
    ]
    db.executemany(
        "INSERT INTO books(isbn,title,author,category,total_copies,available_copies) VALUES (?,?,?,?,?,?)",
        books,
    )
    members = [
        ("Aarav Patel", "aarav.patel@example.edu", "9876501001", "AI & ML"),
        ("Diya Shah", "diya.shah@example.edu", "9876501002", "Data Science"),
        ("Rohan Mehta", "rohan.mehta@example.edu", "9876501003", "Computer Engineering"),
        ("Ananya Desai", "ananya.desai@example.edu", "9876501004", "AI & ML"),
        ("Kabir Joshi", "kabir.joshi@example.edu", "9876501005", "Data Science"),
    ]
    db.executemany(
        "INSERT INTO members(name,email,phone,department) VALUES (?,?,?,?)", members
    )
    db.commit()

    today = date.today()
    first_book = db.execute("SELECT id FROM books ORDER BY id LIMIT 1").fetchone()[0]
    second_book = db.execute("SELECT id FROM books ORDER BY id LIMIT 1 OFFSET 1").fetchone()[0]
    first_member = db.execute("SELECT id FROM members ORDER BY id LIMIT 1").fetchone()[0]
    second_member = db.execute("SELECT id FROM members ORDER BY id LIMIT 1 OFFSET 1").fetchone()[0]
    sample_loans = [
        (first_book, first_member, today.isoformat(), (today + timedelta(days=7)).isoformat(), None),
        (second_book, second_member, today.isoformat(), (today + timedelta(days=14)).isoformat(), None),
    ]
    db.executemany(
        "INSERT INTO loans(book_id,member_id,issue_date,due_date,return_date) VALUES (?,?,?,?,?)",
        sample_loans,
    )
    db.execute("UPDATE books SET available_copies = available_copies - 1 WHERE id IN (?,?)", (first_book, second_book))
    db.commit()
