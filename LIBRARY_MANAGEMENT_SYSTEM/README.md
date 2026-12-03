# Library Management System

A small web-based Library Management System built with **Python, Flask, SQLite, HTML and CSS**. It is intended as a local Software Engineering laboratory project and can be opened and run from Visual Studio Code.

## What the project does

- Shows an overview of total book copies, titles, members, current issues and overdue loans.
- Adds, edits, searches and lists books in the catalogue.
- Registers, edits, searches and lists library members.
- Issues a book to a registered member and records its expected due date.
- Records returns and updates the available-copy count.
- Displays circulation and category summaries in the Reports section.
- Validates required fields, unique ISBNs and member email addresses, available stock and due dates.
- Uses parameterized SQLite statements and foreign-key constraints for data integrity.

## Software and prerequisites

- Python 3.10 or later
- Visual Studio Code
- Python extension for VS Code (recommended)
- A web browser

No separate database server is required. SQLite creates a local database automatically on the first run.

## Run the project in VS Code (Windows)

1. Extract the ZIP file to a normal folder, for example `C:\Projects\library_management_system`.
2. Open Visual Studio Code and choose **File → Open Folder**. Select the extracted `library_management_system` folder.
3. Open **Terminal → New Terminal**.
4. Create a virtual environment:

   ```powershell
   py -m venv .venv
   ```

5. Activate it:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, run this once in that terminal and activate again:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ```

6. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

7. Start the website:

   ```powershell
   python app.py
   ```

8. Open the local address printed in the terminal, normally **http://127.0.0.1:5000**.
9. Press `Ctrl+C` in the terminal to stop the server.

### macOS / Linux

Use `python3 -m venv .venv`, activate with `source .venv/bin/activate`, install with `python -m pip install -r requirements.txt`, and start with `python app.py`.

## First run and demo data

The first run creates `instance/library.db` and inserts sample books and members. Two sample issue records are also created so the dashboard and circulation page have something to show. The demo records can be edited or removed where the application permits it. The database file is local to this project folder.

To reset the demo database, stop the Flask server, delete `instance/library.db`, and start the application again. The database and sample records will be recreated.

## Project structure

```text
library_management_system/
├── app.py                      # Local development entry point
├── config.py                   # Application settings
├── requirements.txt            # Python packages
├── app/
│   ├── __init__.py             # Flask application factory
│   ├── db.py                   # SQLite connection, schema and sample data
│   ├── routes.py               # Pages, operations and validation
│   ├── templates/              # Jinja2 HTML pages
│   └── static/
│       ├── css/style.css       # Responsive interface styles
│       └── js/app.js           # Small browser interactions
├── tests/test_app.py           # Automated functional tests
├── docs/                       # Project notes and software metrics
├── screenshots/                # Screenshots for the SRS
└── instance/                   # Auto-created local SQLite database
```

## Run the automated tests

Install the requirements, then run:

```powershell
python -m pytest -v
```

The tests cover dashboard loading, adding a book, duplicate ISBN validation, issuing a book, returning a book, and prevention of issuing unavailable stock.

## Data model

- **Book**: ISBN, title, author, category, total copies and available copies.
- **Member**: name, email, phone number and department.
- **Loan**: linked book and member, issue date, due date and optional return date.

A loan is considered overdue when it has not been returned and its due date is earlier than the current date.

## Scope and limitations

This is a classroom demonstration application. It is designed for local use and does not include multi-user authentication, role management, online hosting, barcode scanning, automated email reminders or fine collection. Do not expose the development server to the public internet or store real personal information in the sample database.

## Suggested demonstration sequence

1. Open the dashboard and explain the summary cards.
2. Open Book catalogue and add a book.
3. Open Members and register a member.
4. Use Issue & returns to issue the book to that member.
5. Show the reduced available-copy count and new loan record.
6. Mark the book as returned and show the available-copy count increase.
7. Open Reports and explain the category and circulation totals.

## Academic submission note

Replace the student-detail placeholders in the SRS with your own details. Before submission, run the project yourself, take fresh screenshots if you change the interface, and make sure you can explain the database tables, validation rules, test cases and metric formulas.
