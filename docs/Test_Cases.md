# Test case design – final exam

Expected results were written before execution (Jira TSRT-44; they are the assertions in `tests/`).
Initial conditions for every test: `sql/schema.sql` + `sql/seed.sql` loaded again into MySQL 8.4, application clock 2026-12-09 12:00:00.
Types: N normal, NEG negative/invalid input, BVA boundary value, INT integration, REG regression (rerun after the new module).

| Test ID | Req. | Type | Preconditions | Test data | Steps | Expected result |
|---|---|---|---|---|---|---|
| TC-01 | FR-01 | N, REG | seed data (12 requests) | device 1, "Screen flickers after waking up." | POST /requests/new | request 13 with status NEW, opened_at = clock, confirmation shown |
| TC-02 | FR-01 | NEG, REG | seed data | device 1, description "   " | POST /requests/new | message "must not be empty"; still 12 requests |
| TC-03 | FR-02 | NEG, N, REG | request 1 NEW; acting as coordinator 1 | technician_id 2 (coordinator), then 4 | assign twice | 1st rejected ("not a technician"), status NEW; 2nd: ASSIGNED, technician 4, coordinator 1 |
| TC-04 | FR-03 | BVA, NEG, REG | request 3 ASSIGNED to technician 3 | labour −0.01; then 0.00 + 0.00 | submit quote twice | −0.01 rejected, 0 quotes; 0.00 accepted: total 0.00, PENDING, request QUOTED |
| TC-05 | FR-04, FR-06 | INT, NEG, REG | request 5 QUOTED, quote 1 PENDING; acting as technician 3 | – | start repair; accept quote 1; start repair | 1st start rejected, 4 repairs; after acceptance: IN_REPAIR, 1 repair row, started_at = clock |
| TC-06 | FR-05, FR-06 | NEG, REG | request 7, quote 3 PENDING | decision DECLINED, then ACCEPTED | decline; decide again; start repair | CLOSED_NO_REPAIR with closed_at; second decision rejected; repair rejected; 4 repairs |
| TC-07 | FR-07 | N, NEG, REG | request 8 IN_REPAIR (technician 3) | work notes | complete as coordinator; complete as technician; return as coordinator | coordinator rejected; REPAIRED with completed_at; RETURNED with closed_at |
| TC-08 | FR-08a | N, REG | seed data | technician 3 | GET /technicians/3/open | order 10, 8, 5, 3, 7; request 12 (closed) not listed; "5 open request(s)" |
| TC-09 | FR-08b | N, REG | seed data | – | GET /quotes/pending | quotes 1, 2, 3 with 5, 4, 1 days; "3 quote(s) pending" |
| TC-10 | NFR-01 | NEG, INT, REG | seed data | the 8 statements T1–T8 of integrity_tests.sql | execute directly in MySQL | errors 1452, 1452, 1452, 3819, 1062, 1451, 3819, 1062; counts 4 repairs, 8 quotes, 2 NEW |
| TC-11 | Status model (§4), NFR-01, TR-02 | NEG, REG | request 3 ASSIGNED, 0 quotes | UPDATE status = 'IN_REPAIR' | execute directly in MySQL | statement rejected; status stays ASSIGNED |
| TC-12 | FR-09 | BVA | quote 3 PENDING, quoted 2026-12-08; threshold 3 | clock 2026-12-10 and 2026-12-11 | GET / at both dates | 2 days (threshold − 1): no alert for quote 3; 3 days (= threshold): alert |
| TC-13 | FR-09, FR-10 | N | seed data, thresholds 3 / 5 | clock 2026-12-09 | GET / | 4 alerts: quotes of requests 5, 6; repairs of requests 8 (6 days), 9 (5 days); "4 alerts" |
| TC-14 | FR-11 | INT | seed data | accept quote 1; complete repair of request 8 | reload after each change | 4 → 3 alerts (quote 1 gone) → 2 alerts (repair 8 gone) |
| TC-15 | FR-11 | BVA, NEG | threshold QUOTE = 3 | technician "4"; coordinator "0", "31", "abc", "1", "30"; direct UPDATE 0 | POST /alerts/settings; SQL | technician, 0, 31, abc rejected (value stays 3); 1 and 30 accepted; SQL rejected with 3819 |
| TC-16 | FR-10 | BVA | repair of request 9 started 2026-12-04; threshold 5 | clock 2026-12-08 and 2026-12-09 | GET / at both dates | 4 days: no alert; 5 days: alert |
| TC-17 | FR-11 | NEG | thresholds set to 30 / 30 | – | GET /, GET /alerts/settings | no alert panel in the page; "Active alerts now: 0" |

Regression set (run before the module and rerun after it with the same data): TC-01..TC-11.
Boundary values: costs (−0.01 / 0.00), waiting days (threshold − 1 / threshold) for both rules, threshold limits (0 / 1 / 30 / 31).
