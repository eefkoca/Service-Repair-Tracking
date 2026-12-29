"""Test cases for the midterm functions FR-01..FR-08 and NFR-01.

Test IDs match the test case table in the final report (TC-01..TC-11).
Expected results were written before execution (see docs/Test_Cases.md).
"""
import pymysql
import pytest

from conftest import act_as, q


def count(sql, table, where="1=1", args=()):
    return q(sql, f"SELECT COUNT(*) AS n FROM {table} WHERE {where}", args)[0]["n"]


# TC-01 FR-01 normal --------------------------------------------------------------
def test_TC01_open_request_normal(client, sql, actual):
    resp = client.post("/requests/new", data={"device_id": "1", "problem": "Screen flickers after waking up."},
                       follow_redirects=True)
    row = q(sql, "SELECT * FROM service_request ORDER BY request_id DESC LIMIT 1")[0]
    actual(f"HTTP {resp.status_code}; new request {row['request_id']} status={row['status']} "
           f"opened_at={row['opened_at']}; requests in DB={count(sql, 'service_request')}")
    assert resp.status_code == 200
    assert row["request_id"] == 13 and row["status"] == "NEW" and row["device_id"] == 1
    assert str(row["opened_at"]) == "2026-12-09 12:00:00"
    assert b"opened with status NEW" in resp.data


# TC-02 FR-01 negative (empty / whitespace-only description) ----------------------
def test_TC02_open_request_empty_description_rejected(client, sql, actual):
    before = count(sql, "service_request")
    resp = client.post("/requests/new", data={"device_id": "1", "problem": "   "}, follow_redirects=True)
    after = count(sql, "service_request")
    actual(f"HTTP {resp.status_code}; message shown={b'must not be empty' in resp.data}; "
           f"requests before={before} after={after}")
    assert b"must not be empty" in resp.data
    assert before == after == 12


# TC-03 FR-02 negative + normal (only a TECHNICIAN can be assigned) ---------------
def test_TC03_assign_coordinator_rejected_technician_accepted(client, sql, actual):
    act_as(client, 1)  # Selin Aksoy, coordinator
    bad = client.post("/requests/1/assign", data={"technician_id": "2"}, follow_redirects=True)
    after_bad = q(sql, "SELECT status, technician_id FROM service_request WHERE request_id = 1")[0]
    good = client.post("/requests/1/assign", data={"technician_id": "4"}, follow_redirects=True)
    after_good = q(sql, "SELECT status, technician_id, coordinator_id, assigned_at "
                        "FROM service_request WHERE request_id = 1")[0]
    actual(f"assign employee 2 (coordinator): rejected={b'not a technician' in bad.data}, "
           f"status={after_bad['status']}; assign employee 4: status={after_good['status']}, "
           f"technician={after_good['technician_id']}, coordinator={after_good['coordinator_id']}")
    assert b"not a technician" in bad.data and after_bad["status"] == "NEW" and after_bad["technician_id"] is None
    assert after_good["status"] == "ASSIGNED" and after_good["technician_id"] == 4
    assert after_good["coordinator_id"] == 1 and str(after_good["assigned_at"]) == "2026-12-09 12:00:00"


# TC-04 FR-03 boundary values for costs (-0.01 / 0.00) ----------------------------
def test_TC04_quote_cost_boundaries(client, sql, actual):
    act_as(client, 3)  # Mehmet Kaya, technician of request 3
    neg = client.post("/requests/3/quote", data={"notes": "Fan clogged", "labor_cost": "-0.01",
                                                 "parts_cost": "0.00"}, follow_redirects=True)
    n_after_neg = count(sql, "quote", "request_id = 3")
    zero = client.post("/requests/3/quote", data={"notes": "Fan clogged; cleaning only", "labor_cost": "0.00",
                                                  "parts_cost": "0.00"}, follow_redirects=True)
    row = q(sql, "SELECT q.total_amount, q.decision, sr.status FROM quote q "
                 "JOIN service_request sr ON sr.request_id = q.request_id WHERE q.request_id = 3")
    actual(f"labour -0.01: rejected={b'must not be negative' in neg.data}, quotes={n_after_neg}; "
           f"labour 0.00 + parts 0.00: total={row[0]['total_amount'] if row else None}, "
           f"decision={row[0]['decision'] if row else None}, status={row[0]['status'] if row else None}")
    assert b"must not be negative" in neg.data and n_after_neg == 0
    assert len(row) == 1 and float(row[0]["total_amount"]) == 0.0
    assert row[0]["decision"] == "PENDING" and row[0]["status"] == "QUOTED"


# TC-05 FR-04 + FR-06 integration: no repair before acceptance, then accept + start
def test_TC05_repair_only_after_acceptance(client, sql, actual):
    act_as(client, 3)  # technician of request 5 (quote 1 PENDING)
    early = client.post("/requests/5/start", follow_redirects=True)
    repairs_after_early = count(sql, "repair")
    client.post("/quotes/1/decide", data={"decision": "ACCEPTED"})
    client.post("/requests/5/start", follow_redirects=True)
    st = q(sql, "SELECT status FROM service_request WHERE request_id = 5")[0]["status"]
    rep = q(sql, "SELECT r.started_at, r.quote_decision FROM repair r WHERE r.quote_id = 1")
    actual(f"start before acceptance: rejected={b'only start after the quote is ACCEPTED' in early.data}, "
           f"repairs={repairs_after_early}; after ACCEPTED: status={st}, repair rows={len(rep)}, "
           f"started_at={rep[0]['started_at'] if rep else None}")
    assert b"only start after the quote is ACCEPTED" in early.data and repairs_after_early == 4
    assert st == "IN_REPAIR" and len(rep) == 1 and str(rep[0]["started_at"]) == "2026-12-09 12:00:00"


# TC-06 FR-05 negative: declined quote closes request; repair stays impossible ----
def test_TC06_declined_quote_closes_request(client, sql, actual):
    act_as(client, 3)
    client.post("/quotes/3/decide", data={"decision": "DECLINED"})
    req = q(sql, "SELECT status, closed_at FROM service_request WHERE request_id = 7")[0]
    again = client.post("/quotes/3/decide", data={"decision": "ACCEPTED"}, follow_redirects=True)
    start = client.post("/requests/7/start", follow_redirects=True)
    actual(f"after DECLINED: status={req['status']}, closed_at={req['closed_at']}; second decision rejected="
           f"{b'already decided' in again.data}; start repair rejected="
           f"{b'only start after the quote is ACCEPTED' in start.data}; repairs={count(sql, 'repair')}")
    assert req["status"] == "CLOSED_NO_REPAIR" and str(req["closed_at"]) == "2026-12-09 12:00:00"
    assert b"already decided" in again.data
    assert b"only start after the quote is ACCEPTED" in start.data and count(sql, "repair") == 4


# TC-07 FR-07 normal: technician completes, coordinator records the return --------
def test_TC07_complete_and_return(client, sql, actual):
    act_as(client, 1)  # coordinator may not complete a repair (TR-01)
    wrong = client.post("/requests/8/complete", data={"work_notes": "x"}, follow_redirects=True)
    act_as(client, 3)
    client.post("/requests/8/complete", data={"work_notes": "SSD replaced, OS reinstalled, tests passed."})
    mid = q(sql, "SELECT sr.status, r.completed_at FROM service_request sr JOIN quote qu ON qu.request_id = "
                 "sr.request_id JOIN repair r ON r.quote_id = qu.quote_id WHERE sr.request_id = 8")[0]
    act_as(client, 1)
    client.post("/requests/8/return")
    end = q(sql, "SELECT status, closed_at FROM service_request WHERE request_id = 8")[0]
    actual(f"coordinator completing: rejected={b'Only the assigned technician' in wrong.data}; technician "
           f"completes: status={mid['status']}, completed_at={mid['completed_at']}; coordinator returns: "
           f"status={end['status']}, closed_at={end['closed_at']}")
    assert b"Only the assigned technician" in wrong.data
    assert mid["status"] == "REPAIRED" and str(mid["completed_at"]) == "2026-12-09 12:00:00"
    assert end["status"] == "RETURNED" and str(end["closed_at"]) == "2026-12-09 12:00:00"


# TC-08 FR-08a normal: open requests of technician 3 (midterm Query 1) -------------
def test_TC08_technician_open_requests(client, actual):
    resp = client.get("/technicians/3/open")
    html = resp.data.decode()
    # Read the order only inside the work-list table (TSRT-48: the alert panel of the
    # new module also links to requests and broke the first version of this oracle).
    table = html.split('data-testid="open-list"')[1].split("</table>")[0]
    order = [rid for rid in (10, 8, 5, 3, 7, 12) if f'/requests/{rid}"' in table]
    positions = sorted(order, key=lambda rid: table.index(f'/requests/{rid}"'))
    actual(f"HTTP {resp.status_code}; listed requests in order {positions}; "
           f"request 12 listed={'/requests/12\"' in table}; '5 open request(s)' shown={'5 open request(s)' in html}")
    assert positions == [10, 8, 5, 3, 7]
    assert "5 open request(s)" in html


# TC-09 FR-08b normal: quotes awaiting a decision (midterm Query 2) ----------------
def test_TC09_pending_quotes(client, actual):
    html = client.get("/quotes/pending").data.decode()
    rows = html.split("<tr>")[2:]
    found = [(r.split("<td>")[1].split("<")[0], r.split("<td>")[9].split("<")[0]) for r in rows]
    actual(f"(quote, days waiting) = {found}; '3 quote(s) pending' shown={'3 quote(s) pending' in html}")
    assert found == [("1", "5"), ("2", "4"), ("3", "1")]
    assert "3 quote(s) pending" in html


# TC-10 NFR-01 negative / integration: the 8 invalid statements of integrity_tests.sql
INTEGRITY = [
    ("T1", "INSERT INTO repair (quote_id, started_at) VALUES (1, '2026-12-09 10:00:00')", 1452),
    ("T2", "INSERT INTO repair (quote_id, started_at) VALUES (8, '2026-12-09 10:00:00')", 1452),
    ("T3", "UPDATE service_request SET status='ASSIGNED', coordinator_id=1, technician_id=1, "
           "assigned_at='2026-12-09 10:00:00' WHERE request_id=1", 1452),
    ("T4", "INSERT INTO quote (request_id, inspection_notes, labor_cost, parts_cost) "
           "VALUES (4, 'Invalid test quote', -10.00, 50.00)", 3819),
    ("T5", "INSERT INTO quote (request_id, inspection_notes, labor_cost, parts_cost) "
           "VALUES (5, 'Duplicate test quote', 100.00, 0.00)", 1062),
    ("T6", "UPDATE quote SET decision='DECLINED' WHERE quote_id=4", 1451),
    ("T7", "UPDATE service_request SET status='RETURNED' WHERE request_id=10", 3819),
    ("T8", "INSERT INTO repair (quote_id, started_at) VALUES (4, '2026-12-09 10:00:00')", 1062),
]


def test_TC10_database_rejects_invalid_operations(app, sql, actual):
    got = {}
    for tid, stmt, _code in INTEGRITY:
        try:
            q(sql, stmt)
            got[tid] = "ACCEPTED"
        except pymysql.MySQLError as exc:
            got[tid] = exc.args[0]
    counts = q(sql, "SELECT (SELECT COUNT(*) FROM repair) r, (SELECT COUNT(*) FROM quote) qn, "
                    "(SELECT COUNT(*) FROM service_request WHERE status='NEW') n")[0]
    actual(f"error codes {got}; repairs={counts['r']}, quotes={counts['qn']}, NEW requests={counts['n']}")
    assert got == {tid: code for tid, _s, code in INTEGRITY}
    assert (counts["r"], counts["qn"], counts["n"]) == (4, 8, 2)


# TC-11 Status model (section 4) / static review TR-02: an invalid status transition
def test_TC11_invalid_status_transition_rejected(app, sql, actual):
    try:
        q(sql, "UPDATE service_request SET status='IN_REPAIR' WHERE request_id=3")
        outcome = "ACCEPTED"
    except pymysql.MySQLError as exc:
        outcome = f"rejected with error {exc.args[0]}: {exc.args[1]}"
    row = q(sql, "SELECT status FROM service_request WHERE request_id=3")[0]
    quotes = q(sql, "SELECT COUNT(*) AS n FROM quote WHERE request_id=3")[0]["n"]
    actual(f"UPDATE request 3 ASSIGNED -> IN_REPAIR with {quotes} quotes: {outcome}; status now {row['status']}")
    assert outcome.startswith("rejected")
    assert row["status"] == "ASSIGNED"
