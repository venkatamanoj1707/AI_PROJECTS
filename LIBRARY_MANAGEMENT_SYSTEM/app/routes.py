"""Page routes and validation for the Library Management System."""
from datetime import date, datetime
import sqlite3
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from app.db import get_db

bp = Blueprint("main", __name__)


def _required(form, *names):
    return all((form.get(name) or "").strip() for name in names)


def _int_value(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _book_or_404(book_id):
    row = get_db().execute("SELECT * FROM books WHERE id = ?", (book_id,)).fetchone()
    if row is None:
        abort(404)
    return row


def _member_or_404(member_id):
    row = get_db().execute("SELECT * FROM members WHERE id = ?", (member_id,)).fetchone()
    if row is None:
        abort(404)
    return row


def _loan_or_404(loan_id):
    row = get_db().execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()
    if row is None:
        abort(404)
    return row


@bp.app_template_filter("date_label")
def date_label(value):
    if not value:
        return "-"
    try:
        return datetime.strptime(value, "%Y-%m-%d").strftime("%d %b %Y")
    except ValueError:
        return value


@bp.app_template_filter("loan_status")
def loan_status(loan):
    if loan["return_date"]:
        return "Returned"
    if loan["due_date"] < date.today().isoformat():
        return "Overdue"
    return "Issued"


@bp.route("/")
def dashboard():
    db = get_db()
    stats = {
        "books": db.execute("SELECT COALESCE(SUM(total_copies),0) FROM books").fetchone()[0],
        "titles": db.execute("SELECT COUNT(*) FROM books").fetchone()[0],
        "members": db.execute("SELECT COUNT(*) FROM members").fetchone()[0],
        "issued": db.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL").fetchone()[0],
        "overdue": db.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < ?", (date.today().isoformat(),)).fetchone()[0],
    }
    recent = db.execute(
        """SELECT l.*, b.title AS book_title, m.name AS member_name
           FROM loans l JOIN books b ON b.id=l.book_id JOIN members m ON m.id=l.member_id
           ORDER BY l.id DESC LIMIT 6"""
    ).fetchall()
    low_stock = db.execute(
        "SELECT * FROM books WHERE available_copies <= 1 ORDER BY available_copies, title LIMIT 5"
    ).fetchall()
    return render_template("dashboard.html", stats=stats, recent=recent, low_stock=low_stock)


@bp.route("/books")
def books():
    q = (request.args.get("q") or "").strip()
    db = get_db()
    rows = db.execute(
        """SELECT * FROM books WHERE (? = '' OR title LIKE ? OR author LIKE ? OR isbn LIKE ? OR category LIKE ?)
           ORDER BY title""",
        (q, f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"),
    ).fetchall()
    return render_template("books.html", books=rows, q=q)


@bp.route("/books/new", methods=["GET", "POST"])
def book_new():
    if request.method == "POST":
        form = request.form
        if not _required(form, "isbn", "title", "author", "category", "total_copies"):
            flash("Please complete all book details.", "error")
        else:
            total = _int_value(form.get("total_copies"), -1)
            if total < 1:
                flash("Total copies must be at least 1.", "error")
            else:
                try:
                    db = get_db()
                    db.execute(
                        "INSERT INTO books(isbn,title,author,category,total_copies,available_copies) VALUES (?,?,?,?,?,?)",
                        (form["isbn"].strip(), form["title"].strip(), form["author"].strip(), form["category"].strip(), total, total),
                    )
                    db.commit()
                    flash("Book added to the catalogue.", "success")
                    return redirect(url_for("main.books"))
                except sqlite3.IntegrityError:
                    flash("That ISBN is already registered. Use a unique ISBN.", "error")
    return render_template("book_form.html", book=None, page_title="Add a book")


@bp.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def book_edit(book_id):
    book = _book_or_404(book_id)
    if request.method == "POST":
        form = request.form
        if not _required(form, "isbn", "title", "author", "category", "total_copies"):
            flash("Please complete all book details.", "error")
        else:
            total = _int_value(form.get("total_copies"), -1)
            issued_count = book["total_copies"] - book["available_copies"]
            if total < max(1, issued_count):
                flash(f"Total copies cannot be less than the {issued_count} copy/copies currently on loan.", "error")
            else:
                try:
                    db = get_db()
                    db.execute(
                        "UPDATE books SET isbn=?,title=?,author=?,category=?,total_copies=?,available_copies=? WHERE id=?",
                        (form["isbn"].strip(), form["title"].strip(), form["author"].strip(), form["category"].strip(), total, total-issued_count, book_id),
                    )
                    db.commit()
                    flash("Book details updated.", "success")
                    return redirect(url_for("main.books"))
                except sqlite3.IntegrityError:
                    flash("That ISBN is already registered for another book.", "error")
    return render_template("book_form.html", book=book, page_title="Edit book")


@bp.post("/books/<int:book_id>/delete")
def book_delete(book_id):
    _book_or_404(book_id)
    db = get_db()
    history = db.execute("SELECT COUNT(*) FROM loans WHERE book_id=?", (book_id,)).fetchone()[0]
    if history:
        flash("This book has loan history and cannot be deleted. You can edit its details instead.", "error")
    else:
        db.execute("DELETE FROM books WHERE id=?", (book_id,))
        db.commit()
        flash("Book removed from the catalogue.", "success")
    return redirect(url_for("main.books"))


@bp.route("/members")
def members():
    q = (request.args.get("q") or "").strip()
    rows = get_db().execute(
        """SELECT * FROM members WHERE (?='' OR name LIKE ? OR email LIKE ? OR department LIKE ? OR phone LIKE ?)
           ORDER BY name""",
        (q, f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"),
    ).fetchall()
    return render_template("members.html", members=rows, q=q)


@bp.route("/members/new", methods=["GET", "POST"])
def member_new():
    if request.method == "POST":
        form = request.form
        if not _required(form, "name", "email", "phone", "department"):
            flash("Please complete all member details.", "error")
        else:
            try:
                db = get_db()
                db.execute(
                    "INSERT INTO members(name,email,phone,department) VALUES (?,?,?,?)",
                    (form["name"].strip(), form["email"].strip().lower(), form["phone"].strip(), form["department"].strip()),
                )
                db.commit()
                flash("Member registered successfully.", "success")
                return redirect(url_for("main.members"))
            except sqlite3.IntegrityError:
                flash("A member with this email address already exists.", "error")
    return render_template("member_form.html", member=None, page_title="Add a member")


@bp.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
def member_edit(member_id):
    member = _member_or_404(member_id)
    if request.method == "POST":
        form = request.form
        if not _required(form, "name", "email", "phone", "department"):
            flash("Please complete all member details.", "error")
        else:
            try:
                db = get_db()
                db.execute(
                    "UPDATE members SET name=?,email=?,phone=?,department=? WHERE id=?",
                    (form["name"].strip(), form["email"].strip().lower(), form["phone"].strip(), form["department"].strip(), member_id),
                )
                db.commit()
                flash("Member details updated.", "success")
                return redirect(url_for("main.members"))
            except sqlite3.IntegrityError:
                flash("A different member already uses this email address.", "error")
    return render_template("member_form.html", member=member, page_title="Edit member")


@bp.post("/members/<int:member_id>/delete")
def member_delete(member_id):
    _member_or_404(member_id)
    db = get_db()
    history = db.execute("SELECT COUNT(*) FROM loans WHERE member_id=?", (member_id,)).fetchone()[0]
    if history:
        flash("This member has loan history and cannot be deleted.", "error")
    else:
        db.execute("DELETE FROM members WHERE id=?", (member_id,))
        db.commit()
        flash("Member record deleted.", "success")
    return redirect(url_for("main.members"))


@bp.route("/loans")
def loans():
    q = (request.args.get("q") or "").strip()
    rows = get_db().execute(
        """SELECT l.*, b.title AS book_title, b.isbn, m.name AS member_name, m.email AS member_email
           FROM loans l JOIN books b ON b.id=l.book_id JOIN members m ON m.id=l.member_id
           WHERE (?='' OR b.title LIKE ? OR m.name LIKE ? OR b.isbn LIKE ?)
           ORDER BY CASE WHEN l.return_date IS NULL AND l.due_date < date('now') THEN 0
                         WHEN l.return_date IS NULL THEN 1 ELSE 2 END, l.due_date""",
        (q, f"%{q}%", f"%{q}%", f"%{q}%"),
    ).fetchall()
    return render_template("loans.html", loans=rows, q=q)


@bp.route("/loans/new", methods=["GET", "POST"])
def loan_new():
    db = get_db()
    if request.method == "POST":
        book_id = _int_value(request.form.get("book_id"), -1)
        member_id = _int_value(request.form.get("member_id"), -1)
        due_date = (request.form.get("due_date") or "").strip()
        book = db.execute("SELECT * FROM books WHERE id=?", (book_id,)).fetchone()
        member = db.execute("SELECT * FROM members WHERE id=?", (member_id,)).fetchone()
        try:
            parsed_due = datetime.strptime(due_date, "%Y-%m-%d").date()
        except ValueError:
            parsed_due = None
        if book is None or member is None:
            flash("Select a valid book and member.", "error")
        elif book["available_copies"] < 1:
            flash("No available copy of this book is currently in the library.", "error")
        elif parsed_due is None or parsed_due < date.today():
            flash("Choose a valid due date that is today or later.", "error")
        else:
            today = date.today().isoformat()
            db.execute(
                "INSERT INTO loans(book_id,member_id,issue_date,due_date) VALUES (?,?,?,?)",
                (book_id, member_id, today, parsed_due.isoformat()),
            )
            db.execute("UPDATE books SET available_copies=available_copies-1 WHERE id=?", (book_id,))
            db.commit()
            flash("Book issued successfully.", "success")
            return redirect(url_for("main.loans"))
    available_books = db.execute("SELECT * FROM books WHERE available_copies > 0 ORDER BY title").fetchall()
    all_members = db.execute("SELECT * FROM members ORDER BY name").fetchall()
    default_due = date.today().isoformat()
    return render_template("loan_form.html", books=available_books, members=all_members, default_due=default_due)


@bp.post("/loans/<int:loan_id>/return")
def loan_return(loan_id):
    loan = _loan_or_404(loan_id)
    if loan["return_date"]:
        flash("This book has already been marked as returned.", "error")
    else:
        db = get_db()
        db.execute("UPDATE loans SET return_date=? WHERE id=?", (date.today().isoformat(), loan_id))
        db.execute("UPDATE books SET available_copies=available_copies+1 WHERE id=?", (loan["book_id"],))
        db.commit()
        flash("Book return recorded. The available copy count has been updated.", "success")
    return redirect(url_for("main.loans"))


@bp.route("/reports")
def reports():
    db = get_db()
    by_category = db.execute(
        "SELECT category, COUNT(*) AS titles, SUM(total_copies) AS copies FROM books GROUP BY category ORDER BY category"
    ).fetchall()
    totals = {
        "available": db.execute("SELECT COALESCE(SUM(available_copies),0) FROM books").fetchone()[0],
        "issued": db.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL").fetchone()[0],
        "returned": db.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NOT NULL").fetchone()[0],
        "overdue": db.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < ?", (date.today().isoformat(),)).fetchone()[0],
    }
    return render_template("reports.html", categories=by_category, totals=totals)


@bp.app_errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404
