"""Test fixtures.

Every test starts from the same initial conditions: schema.sql + seed.sql are
loaded again into a real MySQL server and the application clock is fixed to
2026-12-09 12:00:00 (the date of the midterm data).
"""
import json
import os
import sys

import pymysql
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from app import create_app  # noqa: E402
from init_db import init_db  # noqa: E402

CLOCK = "2026-12-09 12:00:00"
RESULTS = []


@pytest.fixture()
def app():
    init_db(seed=True)
    application = create_app({"TESTING": True, "APP_CLOCK": CLOCK})
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def sql():
    """Direct connection to the test database for preconditions and checks."""
    conn = pymysql.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"), port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"), password=os.environ.get("DB_PASSWORD", ""),
        database="service_tracking", autocommit=True, cursorclass=pymysql.cursors.DictCursor,
    )
    yield conn
    conn.close()


def q(conn, statement, args=()):
    with conn.cursor() as cur:
        cur.execute(statement, args)
        return cur.fetchall()


def act_as(client, employee_id):
    client.post("/act-as", data={"employee_id": employee_id})


@pytest.fixture()
def actual(record_property):
    """Record the observed result of a test so it appears in the evidence files."""
    def _record(text):
        record_property("actual", text)
        print("ACTUAL:", text)
    return _record


def pytest_runtest_logreport(report):
    if report.when == "call" or (report.when == "setup" and report.outcome != "passed"):
        props = dict(report.user_properties)
        RESULTS.append({
            "test": report.nodeid.split("::")[-1],
            "outcome": report.outcome,
            "actual": props.get("actual", ""),
            "duration_s": round(report.duration, 3),
            "error": (report.longreprtext.splitlines()[-1] if report.failed and report.longreprtext else ""),
        })


def pytest_sessionfinish(session, exitstatus):
    out = os.environ.get("RESULTS_JSON")
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(RESULTS, fh, indent=2, default=str)
