# Technical Service and Repair Tracking System (TSRT)

**Student:** Efe Koca (220706037) | **SE 342 Software Validation and Testing** | Midterm 09 Dec 2026, **Final exam 29 Dec 2026** | Individual

A web application (Python Flask + MySQL 8) that tracks a faulty device from the service request to the device return.
The final exam implements all midterm requirements FR-01..FR-08 on the midterm database design and adds one new module:
**Option 3 – rule-based alerts** (FR-09..FR-11).

## Final exam at a glance

| Item | Where |
|---|---|
| Application source | `app/` (Flask), `run.py`, `scripts/init_db.py` |
| Database setup schema | `sql/schema.sql` (tables, constraints, ALERT_RULE, trigger), `sql/seed.sql` (demo data) |
| Automated tests | `tests/` (pytest, 17 test cases TC-01..TC-17), `e2e/` (Playwright browser evidence, demo recording) |
| CI | `.github/workflows/ci.yml` – MySQL 8.4 service, every push; results on branch `ci-results` (`runs/<commit>/`) |
| Test design | `docs/Test_Cases.md` |
| Static review | `docs/Static_Review_Final.md` |
| Updated design | `diagrams/erd.png` (+ `.dot`), `diagrams/use_case_alerts_final.png` (+ `.dot`), `diagrams/surprise_verified_state_machine.*` |
| Final report | `docs/SE342_Final_Report_EfeKoca_220706037.pdf` |
| Video (max. 3 min) | https://youtu.be/Avw7t2ldlxg (YouTube, unlisted, 2:41; the same file SE342_Final_Demo_EfeKoca_220706037.mp4 is in the ZIP) |
| Jira | project TSRT, epic TSRT-35, sprint "Sprint 7 - Final Exam", issues TSRT-35..TSRT-49 |

### New module: rule-based alerts (FR-09..FR-11)

- **FR-09** – alert for every PENDING quote that has waited at least *N* days for the customer decision (rule `QUOTE_PENDING_TOO_LONG`, default 3 days).
- **FR-10** – alert for every repair that has been in progress at least *N* days (rule `REPAIR_TOO_LONG`, default 5 days).
- **FR-11** – alerts are recalculated from the current data on every page load (they disappear when the quote is decided or the repair completed); the alert panel is hidden when no alert exists; a coordinator can set each threshold to a whole number from 1 to 30 (also enforced by `CHECK chk_alert_threshold`).
- Database change: new table `alert_rule`. Defect fix TSRT-47: trigger `trg_request_status_guard` allows only the transitions of the status model.

## How to run the application (Windows, macOS or Linux)

Requirements: **Python 3.10+** and **MySQL 8.0.16+** (tested with MySQL 8.4.13).

```bash
git clone https://github.com/eefkoca/Service-Repair-Tracking.git
cd Service-Repair-Tracking
python -m venv .venv
.venv\Scripts\activate          # Windows   (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
```

Tell the application how to reach MySQL (use your own local MySQL account; nothing is stored in the repository):

```bash
# Windows PowerShell                       # macOS / Linux
$env:DB_USER="root"                         export DB_USER=root
$env:DB_PASSWORD="<your MySQL password>"    export DB_PASSWORD='<your MySQL password>'
```

Optional: `DB_HOST` (default 127.0.0.1), `DB_PORT` (3306), `DB_NAME` (service_tracking).

Create the database and start the web server:

```bash
python scripts/init_db.py        # runs sql/schema.sql + sql/seed.sql (drops and recreates service_tracking)
python run.py                    # open http://127.0.0.1:5000
```

The SQL files can also be run in MySQL Workbench in the order schema.sql, seed.sql (Workbench understands the `DELIMITER` lines of the trigger).

**Demo date.** The seed data is from 1–9 Dec 2026. To see the same waiting times and alerts as in the report and the video, fix the application clock:
`$env:APP_CLOCK="2026-12-09 12:00:00"` (PowerShell) or `export APP_CLOCK="2026-12-09 12:00:00"`. Without it the real date is used.

**Roles.** Login is out of scope (Requirements 1.2). Choose the employee you act as in the top bar:
Selin Aksoy / Burak Tekin (coordinators), Mehmet Kaya / Zeynep Arslan / Emre Polat (technicians). Customer decisions are recorded at the desk.

## How to run the tests

The tests need a MySQL server; **they drop and recreate the database `service_tracking` before every test**.

```bash
python -m pytest tests -v                       # 17 test cases, uses DB_USER / DB_PASSWORD as above
mysql -u root -p --force < sql/integrity_tests.sql   # optional: the 8 midterm negative tests
```

The same tests run on every push in GitHub Actions on MySQL 8.4 (`.github/workflows/ci.yml`). Each run publishes
`pytest_output.txt`, `junit.xml`, `test_results.json` (actual result per test), `integrity_tests_output.txt`,
browser screenshots per Test ID (`evidence/`) and the demo recording to the branch
[`ci-results`](https://github.com/eefkoca/Service-Repair-Tracking/tree/ci-results/runs).

| CI run (commit) | Content | Result |
|---|---|---|
| 56c95b6 | baseline: FR-01..FR-08, before the new module | 10 PASS, 1 FAIL (TC-11 → defect TSRT-47) |
| 992f59d | fix TSRT-47 (status trigger) | 11 PASS (retest TC-11 + regression TC-01..TC-10) |
| 1210e11 | new alerts module + TC-12..TC-17 | 16 PASS, 1 FAIL (regression TC-08 → defect TSRT-48) |
| 7b697a8 | fix TSRT-48 (test oracle), static review fix F-4 | **17 PASS, 0 FAIL** (final run) |

## Status model

| Status | Open? |
|---|---|
| NEW, ASSIGNED, QUOTED, IN_REPAIR, REPAIRED | Open |
| RETURNED, CLOSED_NO_REPAIR | Closed |

Valid transitions (enforced by the application and, since the final, by trigger `trg_request_status_guard`):
NEW → ASSIGNED → QUOTED → IN_REPAIR → REPAIRED → RETURNED, and QUOTED → CLOSED_NO_REPAIR.

## LLM use

An LLM (Claude, Anthropic) was used to draft the code, SQL, tests, documents and diagrams. Verification: every test was
executed on a real MySQL 8.4 server in CI, actual results were recorded per test and compared with expected results
defined before execution; the code was reviewed with a checklist (`docs/Static_Review_Final.md`); two failing tests were
investigated, logged as defects in Jira (TSRT-47, TSRT-48), fixed and retested. Details: final report, section "LLM usage".

---

# Midterm project (09 Dec 2026)

## Jira

- Project (space): **Technical Service and Repair Tracking System**, key **TSRT**
- Board / backlog: https://eefkoca.atlassian.net/jira/software/projects/TSRT/boards/37/backlog
- Timeline: https://eefkoca.atlassian.net/jira/software/projects/TSRT/boards/37/timeline
- Dashboard (work type and priority breakdown of all 28 items, including Done): https://eefkoca.atlassian.net/jira/dashboards/10001
- Structure: 5 epics, 8 stories, 15 tasks, 5 sprints (09 Dec 2026, 10:00–15:00). Requirement IDs (FR-xx, NFR-xx) are in item titles and labels.
- Priorities by difficulty and risk: 5 Highest, 8 High, 9 Medium, 6 Low. Every item has an owner, story points, a due date and a sprint.
- Note: the project Summary page counts only unfinished items, so its priority and work-type charts are empty once everything is Done; use the dashboard above instead.

## Database engine

**MySQL 8.0.16 or later** (CHECK constraints are enforced from 8.0.16). Tested on **MySQL Community Server 8.4.13**, installed locally on Windows, using MySQL Workbench 26.10 (connection root@localhost:3306).

## Order in which the SQL files run

1. `sql/schema.sql` – drops and creates database `service_tracking`, then creates all tables, keys, constraints and indexes (runs on an empty server).
2. `sql/seed.sql` – loads the demo data (8 customers, 12 devices, 5 employees, 12 requests in every status, 8 quotes, 4 repairs).
3. `sql/queries.sql` – Query 1 and Query 2.
4. *(optional)* `sql/integrity_tests.sql` – 8 statements that must all fail; run with `--force`.

Command line example:

```
mysql -u root -p < sql/schema.sql
mysql -u root -p < sql/seed.sql
mysql -u root -p < sql/queries.sql
mysql -u root -p --force < sql/integrity_tests.sql
```

Query outputs are in `outputs/query_outputs.txt`. Screenshots of the local run: `outputs/local_mysql_schema_seed_run.jpg`, `outputs/local_mysql_query1.jpg`, `outputs/local_mysql_query2.jpg`.

Note: MySQL Workbench stops a script at the first error, so to run `integrity_tests.sql` there, run each statement with *Run Current Statement* (Ctrl+Shift+Enter), or use the `mysql --force` command above.

## Which statuses count as open

| Status | Open? |
|---|---|
| NEW, ASSIGNED, QUOTED, IN_REPAIR, REPAIRED | **Open** |
| RETURNED, CLOSED_NO_REPAIR | Closed |

Query 1 lists the open requests assigned to the selected technician (`SET @technician_id = 3;`). Query 2 lists quotes whose decision is `PENDING`.

## Surprise diagram – Verified State Machine

`diagrams/surprise_verified_state_machine.png` (+ `.pdf`, `.svg`, editable `.dot` source) is a UML 2.5 state machine of `service_request.status` that doubles as a validation map. Every transition shows its event [guard] / action, the requirement it realises (FR-xx), the MySQL constraint that enforces the guard and the negative test that proved it (T1–T8, run on MySQL 8.4.13):

- green = guard enforced by the schema and proved by a failing negative test (5 of 7 transitions);
- amber = enforced by the schema, negative test still to write (2 of 7);
- red dashed = illegal paths: one blocked by MySQL (repair after a declined quote, ERROR 1452) and one still possible (NEW -> IN_REPAIR, static review finding TR-02).

It connects the requirements, the ERD constraints, the integrity tests and the static review finding in one picture. Jira: TSRT-29.

## Contents

| Path | Content |
|---|---|
| `docs/Requirements_Specification.docx` / `.pdf` | Scope, assumptions, status model, FR-01..FR-08, NFR-01..NFR-03, traceability |
| `diagrams/use_case_diagram.png` + `.drawio` | Use Case diagram (the `.drawio` file opens and edits in draw.io / diagrams.net) |
| `diagrams/sequence_diagram.png` + `.drawio` (+ `.mmd` source) | Sequence diagram, request opening to quote decision, accept and decline paths |
| `diagrams/erd.png` + `.drawio` (+ `.dot` source) | ER diagram |
| `diagrams/surprise_verified_state_machine.png` (+ `.pdf`, `.svg`, `.dot`) | Surprise diagram: verified UML state machine with requirement, constraint and test coverage |
| `sql/schema.sql`, `sql/seed.sql`, `sql/queries.sql`, `sql/integrity_tests.sql` | Runnable SQL |
| `outputs/query_outputs.txt` + `outputs/local_mysql_*.jpg` | Outputs of both queries and of the integrity tests (local MySQL 8.4.13) |
| `docs/Static_Review_Record.docx` / `.pdf` | Four review methods, technical review with two findings and fixes |
| `presentation/SE342_Midterm_Presentation.pptx` / `.pdf` | 5-slide presentation with speaker notes |

Status history is not included: it is mandatory only for teams of two.
