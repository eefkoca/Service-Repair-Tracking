"""Test cases for the new module: rule-based alerts (FR-09, FR-10, FR-11).

Test IDs TC-12..TC-17 match the test case table in the final report.
The seed data and the clock 2026-12-09 12:00:00 give these waiting times:
quote 1 = 5 days, quote 2 = 4 days, quote 3 = 1 day (PENDING);
repair of request 8 = 6 days, repair of request 9 = 5 days (in progress).
"""
import pymysql
import pytest

from app import create_app
from conftest import act_as, q


def client_at(clock):
    """A client whose application clock is fixed to `clock` (database already loaded)."""
    return create_app({"TESTING": True, "APP_CLOCK": clock}).test_client()


def alert_ids(html):
    """Return the (rule, request) pairs of the alerts shown in the alert panel."""
    found = []
    for part in html.split('data-testid="alert-')[1:]:
        key = part.split('"')[0]
        if key.startswith(("QUOTE_PENDING_TOO_LONG-", "REPAIR_TOO_LONG-")):
            rule, rid = key.rsplit("-", 1)
            found.append((rule, int(rid)))
    return found


# TC-12 FR-09 boundary: quote 3 (quoted 2026-12-08) at threshold-1 and at threshold
def test_TC12_quote_alert_boundary(app, actual):
    at_2 = alert_ids(client_at("2026-12-10 12:00:00").get("/").data.decode())
    at_3 = alert_ids(client_at("2026-12-11 12:00:00").get("/").data.decode())
    q3_at_2 = ("QUOTE_PENDING_TOO_LONG", 7) in at_2
    q3_at_3 = ("QUOTE_PENDING_TOO_LONG", 7) in at_3
    actual(f"quote 3 waiting 2 days (threshold-1): alert shown={q3_at_2}; waiting 3 days (= threshold): "
           f"alert shown={q3_at_3}")
    assert q3_at_2 is False
    assert q3_at_3 is True


# TC-13 FR-09 + FR-10 normal: the alerts for the seed data on 2026-12-09
def test_TC13_alerts_for_seed_data(client, actual):
    html = client.get("/").data.decode()
    shown = alert_ids(html)
    actual(f"alerts shown={shown}; panel title '4 alerts' shown={'4 alerts' in html}")
    assert shown == [("QUOTE_PENDING_TOO_LONG", 5), ("QUOTE_PENDING_TOO_LONG", 6),
                     ("REPAIR_TOO_LONG", 8), ("REPAIR_TOO_LONG", 9)]
    assert "4 alerts" in html
    assert "has waited 5 days" in html and "in progress for 5 days" in html


# TC-14 FR-11 integration: alerts are re-evaluated when the data changes
def test_TC14_alerts_reevaluated_after_data_change(client, actual):
    before = alert_ids(client.get("/").data.decode())
    act_as(client, 1)
    client.post("/quotes/1/decide", data={"decision": "ACCEPTED"})
    after_accept = alert_ids(client.get("/").data.decode())
    act_as(client, 3)
    client.post("/requests/8/complete", data={"work_notes": "Done"})
    after_complete = alert_ids(client.get("/").data.decode())
    actual(f"before={len(before)} alerts; after accepting quote 1={len(after_accept)} "
           f"(quote 1 alert gone={('QUOTE_PENDING_TOO_LONG', 5) not in after_accept}); after completing repair of "
           f"request 8={len(after_complete)} (gone={('REPAIR_TOO_LONG', 8) not in after_complete})")
    assert len(before) == 4
    assert ("QUOTE_PENDING_TOO_LONG", 5) not in after_accept and len(after_accept) == 3
    assert ("REPAIR_TOO_LONG", 8) not in after_complete and len(after_complete) == 2


# TC-15 FR-11 boundary + negative: threshold values 0, 1, 30, 31, "abc"; role check; CHECK
def test_TC15_threshold_validation(client, sql, actual):
    def value():
        return q(sql, "SELECT threshold_days FROM alert_rule WHERE rule_code='QUOTE_PENDING_TOO_LONG'")[0][
            "threshold_days"]

    results = {}
    act_as(client, 3)  # technician
    r = client.post("/alerts/settings", data={"rule_code": "QUOTE_PENDING_TOO_LONG", "threshold_days": "4"},
                    follow_redirects=True)
    results["technician 4"] = ("rejected" if b"Only a service coordinator" in r.data else "accepted", value())
    act_as(client, 1)  # coordinator
    for v in ["0", "31", "abc", "1", "30"]:
        r = client.post("/alerts/settings", data={"rule_code": "QUOTE_PENDING_TOO_LONG", "threshold_days": v},
                        follow_redirects=True)
        results[v] = ("rejected" if b"whole number of days from 1 to 30" in r.data else "accepted", value())
    try:
        q(sql, "UPDATE alert_rule SET threshold_days = 0 WHERE rule_code = 'REPAIR_TOO_LONG'")
        db = "ACCEPTED"
    except pymysql.MySQLError as exc:
        db = exc.args[0]
    actual(f"(result, stored value) per input: {results}; direct UPDATE threshold_days=0: {db}")
    assert results["technician 4"] == ("rejected", 3)
    assert results["0"] == ("rejected", 3) and results["31"] == ("rejected", 3) and results["abc"] == ("rejected", 3)
    assert results["1"] == ("accepted", 1) and results["30"] == ("accepted", 30)
    assert db == 3819


# TC-16 FR-10 boundary: repair of request 9 (started 2026-12-04) at 4 and 5 days
def test_TC16_repair_alert_boundary(app, actual):
    at_4 = alert_ids(client_at("2026-12-08 12:00:00").get("/").data.decode())
    at_5 = alert_ids(client_at("2026-12-09 12:00:00").get("/").data.decode())
    actual(f"repair of request 9 in progress 4 days (threshold-1): alert={('REPAIR_TOO_LONG', 9) in at_4}; "
           f"5 days (= threshold): alert={('REPAIR_TOO_LONG', 9) in at_5}")
    assert ("REPAIR_TOO_LONG", 9) not in at_4
    assert ("REPAIR_TOO_LONG", 9) in at_5


# TC-17 FR-11 negative: no condition holds -> no alert panel at all
def test_TC17_no_alert_panel_when_no_condition_holds(client, actual):
    act_as(client, 1)
    client.post("/alerts/settings", data={"rule_code": "QUOTE_PENDING_TOO_LONG", "threshold_days": "30"})
    client.post("/alerts/settings", data={"rule_code": "REPAIR_TOO_LONG", "threshold_days": "30"})
    html = client.get("/").data.decode()
    settings = client.get("/alerts/settings").data.decode()
    actual(f"alert panel present={'data-testid=\"alerts\"' in html}; alerts={len(alert_ids(html))}; "
           f"settings page shows 'Active alerts now: 0'={'Active alerts now: 0' in settings}")
    assert 'data-testid="alerts"' not in html and alert_ids(html) == []
    assert "Active alerts now: 0" in settings
