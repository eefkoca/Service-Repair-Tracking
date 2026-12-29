"""Browser evidence for selected test cases (Playwright, Chromium).

Runs against the application started with APP_CLOCK=2026-12-09 12:00:00.
Before each scenario the database is reset with schema.sql + seed.sql, so the
screenshots show the same initial conditions as the automated tests.
Usage: python e2e/ui_evidence.py <base_url> <output_dir>
"""
import json
import os
import sys

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from init_db import init_db  # noqa: E402

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000"
OUT = sys.argv[2] if len(sys.argv) > 2 else "evidence"
os.makedirs(OUT, exist_ok=True)
LOG = []


def shot(page, name, note):
    path = os.path.join(OUT, f"{name}.png")
    page.screenshot(path=path, full_page=True)
    LOG.append({"screenshot": f"{name}.png", "note": note, "url": page.url})
    print("screenshot", name, "-", note)


def act_as(page, employee_id):
    with page.expect_navigation():
        page.select_option("[data-testid=actor]", str(employee_id))
    page.wait_for_load_state("networkidle")


def flash(page):
    loc = page.locator("[data-testid^=flash]")
    return loc.first.inner_text() if loc.count() else ""


def scenario_existing(page, h=None):
    # TC-01 open a request
    init_db()
    page.goto(f"{BASE}/requests/new")
    page.select_option("#device_id", "1")
    page.fill("#problem", "Screen flickers after waking up.")
    page.click("button[type=submit]")
    shot(page, "TC-01_open_request", flash(page))

    # TC-02 empty description
    page.goto(f"{BASE}/requests/new")
    page.fill("#problem", "   ")
    page.click("button[type=submit]")
    shot(page, "TC-02_empty_description_rejected", flash(page))

    # TC-03 assign coordinator as technician, then a technician
    init_db()
    page.goto(f"{BASE}/requests/1")
    act_as(page, 1)
    page.select_option("[data-testid=assign-form] select", "2")
    page.click("[data-testid=assign-form] button")
    shot(page, "TC-03a_assign_coordinator_rejected", flash(page))
    page.select_option("[data-testid=assign-form] select", "4")
    page.click("[data-testid=assign-form] button")
    shot(page, "TC-03b_assign_technician_accepted", flash(page))

    # TC-05 repair before acceptance rejected, then accept and start
    init_db()
    page.goto(f"{BASE}/requests/5")
    act_as(page, 3)
    page.click("[data-testid=start-btn]")
    shot(page, "TC-05a_repair_before_acceptance_rejected", flash(page))
    page.click("[data-testid=decide-form] button[value=ACCEPTED]")
    page.click("[data-testid=start-btn]")
    shot(page, "TC-05b_repair_started_after_acceptance", flash(page))

    # TC-06 decline closes the request, repair still rejected
    init_db()
    page.goto(f"{BASE}/requests/7")
    act_as(page, 3)
    page.click("[data-testid=decide-form] button[value=DECLINED]")
    page.click("[data-testid=start-btn]")
    shot(page, "TC-06_declined_then_repair_rejected", flash(page))

    # TC-08 / TC-09 work lists
    init_db()
    page.goto(f"{BASE}/technicians/3/open")
    shot(page, "TC-08_technician_open_requests", page.inner_text("[data-testid=open-count]"))
    page.goto(f"{BASE}/quotes/pending")
    shot(page, "TC-09_pending_quotes", page.inner_text("[data-testid=pending-count]"))


SCENARIOS = [scenario_existing]
try:
    import ui_evidence_alerts  # added with the new module
    SCENARIOS += ui_evidence_alerts.SCENARIOS
except ImportError:
    pass

if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        import types
        helpers = types.SimpleNamespace(shot=shot, act_as=act_as, flash=flash, BASE=BASE, init_db=init_db)
        for scenario in SCENARIOS:
            scenario(page, helpers)
        browser.close()
    init_db()
    with open(os.path.join(OUT, "evidence_log.json"), "w", encoding="utf-8") as fh:
        json.dump(LOG, fh, indent=2)
