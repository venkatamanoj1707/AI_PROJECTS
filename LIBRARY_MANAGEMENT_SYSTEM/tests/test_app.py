"""Functional tests for the Library Management System."""
from datetime import date, timedelta
from app import create_app
from app.db import get_db


def make_client(tmp_path):
    database = tmp_path / "test_library.db"
    app = create_app({
        "TESTING": True,
        "DATABASE": str(database),
        "SEED_DEMO_DATA": False,
        "SECRET_KEY": "test-key",
    })
    client = app.test_client()
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO books(isbn,title,author,category,total_copies,available_copies) VALUES (?,?,?,?,?,?)",
            ("TEST-001", "Test Book", "Test Author", "Testing", 2, 2),
        )
        db.execute(
            "INSERT INTO members(name,email,phone,department) VALUES (?,?,?,?)",
            ("Test Member", "test@example.edu", "9876500000", "Testing"),
        )
        db.commit()
    return app, client


def test_dashboard_loads_and_shows_metrics(tmp_path):
    _app, client = make_client(tmp_path)
    response = client.get("/")
    assert response.status_code == 200
    assert b"BOOK COPIES" in response.data
    assert b"REGISTERED MEMBERS" in response.data


def test_add_book_to_catalogue(tmp_path):
    app, client = make_client(tmp_path)
    response = client.post("/books/new", data={
        "isbn": "TEST-002", "title": "New Book", "author": "A. Writer",
        "category": "Testing", "total_copies": "3",
    }, follow_redirects=True)
    assert response.status_code == 200
    with app.app_context():
        row = get_db().execute("SELECT * FROM books WHERE isbn='TEST-002'").fetchone()
        assert row is not None
        assert row["available_copies"] == 3


def test_duplicate_isbn_is_rejected(tmp_path):
    app, client = make_client(tmp_path)
    response = client.post("/books/new", data={
        "isbn": "TEST-001", "title": "Duplicate", "author": "Someone",
        "category": "Testing", "total_copies": "1",
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"ISBN is already registered" in response.data
    with app.app_context():
        count = get_db().execute("SELECT COUNT(*) FROM books").fetchone()[0]
        assert count == 1


def test_issue_book_decreases_available_copies(tmp_path):
    app, client = make_client(tmp_path)
    due_date = (date.today() + timedelta(days=7)).isoformat()
    response = client.post("/loans/new", data={
        "book_id": "1", "member_id": "1", "due_date": due_date,
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Book issued successfully" in response.data
    with app.app_context():
        available = get_db().execute("SELECT available_copies FROM books WHERE id=1").fetchone()[0]
        assert available == 1


def test_return_book_restores_available_copy(tmp_path):
    app, client = make_client(tmp_path)
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO loans(book_id,member_id,issue_date,due_date) VALUES (1,1,?,?)",
            (date.today().isoformat(), (date.today() + timedelta(days=7)).isoformat()),
        )
        db.execute("UPDATE books SET available_copies=1 WHERE id=1")
        db.commit()
    response = client.post("/loans/1/return", follow_redirects=True)
    assert response.status_code == 200
    assert b"Book return recorded" in response.data
    with app.app_context():
        row = get_db().execute("SELECT available_copies FROM books WHERE id=1").fetchone()
        returned = get_db().execute("SELECT return_date FROM loans WHERE id=1").fetchone()[0]
        assert row["available_copies"] == 2
        assert returned == date.today().isoformat()


def test_cannot_issue_when_no_copy_is_available(tmp_path):
    app, client = make_client(tmp_path)
    with app.app_context():
        get_db().execute("UPDATE books SET available_copies=0 WHERE id=1")
        get_db().commit()
    due_date = (date.today() + timedelta(days=7)).isoformat()
    response = client.post("/loans/new", data={
        "book_id": "1", "member_id": "1", "due_date": due_date,
    }, follow_redirects=True)
    assert b"No available copy" in response.data
    with app.app_context():
        count = get_db().execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        assert count == 0
