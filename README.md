# SE 342 Midterm Project – Technical Service and Repair Tracking System

**Student:** Efe Koca (220706037)  |  **SE 342 Software Testing and Validation – Midterm Project**  |  09 December 2026  |  Individual

## Team member and contribution

| Name | Student number | Contribution |
|---|---|---|
| Efe Koca | 220706037 | Individual project: requirements, Jira plan, UML diagrams, ERD, MySQL schema/seed/queries, static review, presentation |

LLM use: an LLM (Claude) was used to draft documents, SQL and diagrams. Every SQL file was run on my local MySQL 8.4.13 server (MySQL Workbench), eight invalid statements were run to check the integrity rules, and the requirements, Jira stories and UML were cross-checked (this found and corrected review finding TR-01). See slide 5 and `docs/Static_Review_Record.pdf`.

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
