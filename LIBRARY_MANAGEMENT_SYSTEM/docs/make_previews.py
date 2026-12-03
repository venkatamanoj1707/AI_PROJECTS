"""Generate screenshot previews from the same Jinja templates and CSS used by the app.

This renderer is included only so the SRS can show the intended interface before
Flask is installed on the document-authoring workstation. The live application
uses Flask's normal template rendering at runtime.
"""
from pathlib import Path
from types import SimpleNamespace
from jinja2 import Environment, FileSystemLoader
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "app" / "templates"
CSS = ROOT / "app" / "static" / "css" / "style.css"
OUT = ROOT / "screenshots"
OUT.mkdir(exist_ok=True)

class RequestStub:
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.form = {}
        self.args = {}


def make_url_for(endpoint, **kwargs):
    routes = {
        "main.dashboard": "/", "main.books": "/books", "main.book_new": "/books/new",
        "main.book_edit": "/books/1/edit", "main.book_delete": "/books/1/delete",
        "main.members": "/members", "main.member_new": "/members/new",
        "main.member_edit": "/members/1/edit", "main.member_delete": "/members/1/delete",
        "main.loans": "/loans", "main.loan_new": "/loans/new",
        "main.loan_return": "/loans/1/return", "main.reports": "/reports",
        "static": "/app/static/" + kwargs.get("filename", ""),
    }
    return routes.get(endpoint, "#")


def date_label(value):
    from datetime import datetime
    return datetime.strptime(value, "%Y-%m-%d").strftime("%d %b %Y") if value else "-"


def loan_status(item):
    from datetime import date
    if item.get("return_date"):
        return "Returned"
    return "Overdue" if item["due_date"] < date.today().isoformat() else "Issued"


env = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=True)
env.filters["date_label"] = date_label
env.filters["loan_status"] = loan_status

from datetime import date, timedelta
now = date.today()
recent = [
    {"book_title": "Clean Code", "member_name": "Aarav Patel", "issue_date": now.isoformat(), "due_date": (now+timedelta(days=7)).isoformat(), "return_date": None},
    {"book_title": "The Pragmatic Programmer", "member_name": "Diya Shah", "issue_date": (now-timedelta(days=2)).isoformat(), "due_date": (now+timedelta(days=12)).isoformat(), "return_date": None},
    {"book_title": "Fluent Python", "member_name": "Rohan Mehta", "issue_date": (now-timedelta(days=14)).isoformat(), "due_date": (now-timedelta(days=7)).isoformat(), "return_date": (now-timedelta(days=1)).isoformat()},
]
books = [
    {"id":1,"isbn":"9780132350884","title":"Clean Code","author":"Robert C. Martin","category":"Software Engineering","total_copies":5,"available_copies":3},
    {"id":2,"isbn":"9780201616224","title":"The Pragmatic Programmer","author":"Andrew Hunt","category":"Software Engineering","total_copies":4,"available_copies":2},
    {"id":3,"isbn":"9780262033848","title":"Introduction to Algorithms","author":"Thomas H. Cormen","category":"Computer Science","total_copies":3,"available_copies":3},
    {"id":4,"isbn":"9780131103627","title":"The C Programming Language","author":"Brian W. Kernighan","category":"Programming","total_copies":4,"available_copies":1},
    {"id":5,"isbn":"9781491950296","title":"Fluent Python","author":"Luciano Ramalho","category":"Programming","total_copies":3,"available_copies":0},
]

screens = [
    ("dashboard.html", "dashboard.png", {
        "request": RequestStub("main.dashboard"), "url_for": make_url_for,
        "get_flashed_messages": lambda **kw: [],
        "stats": {"books":23,"titles":7,"members":5,"issued":2,"overdue":0},
        "recent": recent,
        "low_stock": [books[3],books[4]],
    }),
    ("books.html", "books.png", {
        "request": RequestStub("main.books"), "url_for": make_url_for,
        "get_flashed_messages": lambda **kw: [], "books": books, "q": "",
    }),
    ("loan_form.html", "issue_book.png", {
        "request": RequestStub("main.loan_new"), "url_for": make_url_for,
        "get_flashed_messages": lambda **kw: [],
        "books": [b for b in books if b["available_copies"] > 0],
        "members": [
            {"id":1,"name":"Aarav Patel","department":"AI & ML"},
            {"id":2,"name":"Diya Shah","department":"Data Science"},
            {"id":3,"name":"Rohan Mehta","department":"Computer Engineering"},
        ],
        "default_due": (now+timedelta(days=14)).isoformat(),
    }),
]

html_pages=[]
for template_name, image_name, context in screens:
    html = env.get_template(template_name).render(**context)
    # CSS is embedded to make each image deterministic and self-contained.
    css = CSS.read_text(encoding="utf-8")
    html = html.replace('<link rel="stylesheet" href="/app/static/css/style.css">', "")
    html = html.replace('</head>', '<style>'+css+'</style></head>')
    html_pages.append((image_name, html))

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, executable_path="/usr/bin/chromium", args=["--no-sandbox"])
    for image_name, html in html_pages:
        page = browser.new_page(viewport={"width":1440,"height":1000}, device_scale_factor=1)
        page.set_content(html, wait_until="domcontentloaded")
        page.screenshot(path=str(OUT / image_name), full_page=True)
        page.close()
    browser.close()
print("Created:", ", ".join(str(p) for p in OUT.glob("*.png")))
