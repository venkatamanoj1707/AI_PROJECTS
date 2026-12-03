# Software Metrics Plan and Measurement Notes

This file records the metrics selected for the Library Management System. A metric is meaningful only when its unit, calculation method, data source and target are stated. Targets below are project acceptance targets, not claims about performance in a production environment.

| Metric | Definition / calculation | Data source | Project target |
|---|---|---|---|
| Source code size | Count of non-empty, non-comment Python source lines (LOC) | Python source files | Keep the application small enough for a laboratory project; record the measured count at submission |
| Cyclomatic complexity | Number of linearly independent paths through a function; commonly calculated from a control-flow graph | Static analysis tool such as Radon | Aim for a per-function complexity of 10 or less; split complex functions when practical |
| Functional test pass rate | Passed tests / executed tests × 100 | `pytest` output | 100% for the included test suite before submission |
| Test coverage | Executed statements / measured statements × 100 | Coverage.py or pytest-cov | Aim for at least 70% statement coverage for core application logic |
| Requirement test coverage | Functional requirements with one or more linked test cases / total functional requirements × 100 | SRS traceability matrix | 100% of listed functional requirements mapped to test cases or a documented manual check |
| Defect density | Confirmed defects / KLOC (thousand lines of code) | Defect log and LOC count | Record discovered defects; fix all severity-1 and severity-2 defects before demonstration |
| Response time | Time from request start to completed response for a defined local test | Browser/network timing or a load-test tool | Typical local page response under 2 seconds with demonstration data |
| Data integrity | Count of successful validation/constraint checks divided by checks executed × 100 | Functional test results | 100% for duplicate ISBN, missing required fields, invalid due dates and stock-availability rules covered by tests |
| Availability-copy consistency | Compare `available_copies` to `total_copies - active loans` for every book | SQLite consistency query | Difference must be zero for each book |

## Measurement procedure

1. Freeze the version being submitted and record the date and Python version.
2. Count non-empty Python source lines; exclude generated files, virtual-environment files, tests and migrations from the application LOC figure, and state the counting rule.
3. Run `python -m pytest -v` and record passed, failed and skipped tests.
4. Run `coverage run -m pytest` followed by `coverage report` after installing Coverage.py, or install `pytest-cov` and use `python -m pytest --cov=app`.
5. Run a static complexity tool (for example, Radon) and record the version and command used. Do not estimate cyclomatic complexity by counting lines.
6. Measure response time on the same computer, browser, dataset and network conditions; record the number of repetitions and report the median or 95th percentile.
7. Reconcile availability counts after issue and return operations.

## Traceability snapshot

| Requirement | Verification |
|---|---|
| FR-01 Dashboard summary | TC-01; manual review of dashboard cards |
| FR-02 Book catalogue management | TC-02 and TC-03; manual edit/search check |
| FR-03 Member management | Manual add, edit, duplicate email and search checks |
| FR-04 Issue a book | TC-04 and TC-06 |
| FR-05 Return a book | TC-05 |
| FR-06 Search records | Manual search checks on books, members and loans |
| FR-07 Reports | Manual review against database totals |

## Interpretation

A target is a planned acceptance threshold. It must not be described as a measured result until the corresponding measurement has been run. For a small student application, a transparent and reproducible measurement record is more useful than an unsupported claim of high quality.
