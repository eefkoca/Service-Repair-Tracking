"""Browser evidence for the alerts module (TC-13, TC-14, TC-15, TC-17)."""


def scenario_alerts(page, h):
    h.init_db()
    page.goto(f"{h.BASE}/")
    h.act_as(page, 1)
    h.shot(page, "TC-13_alerts_for_seed_data", page.inner_text("[data-testid=alerts] h2"))

    # TC-14: accept quote 1 -> its alert disappears
    page.goto(f"{h.BASE}/requests/5")
    h.shot(page, "TC-14a_request_with_alert_banner", page.inner_text("[data-testid=request-alert]"))
    page.click("[data-testid=decide-form] button[value=ACCEPTED]")
    page.goto(f"{h.BASE}/")
    h.shot(page, "TC-14b_alert_gone_after_acceptance", page.inner_text("[data-testid=alerts] h2"))

    # TC-15: invalid threshold rejected, valid accepted
    h.init_db()
    page.goto(f"{h.BASE}/alerts/settings")
    page.fill("[data-testid=form-QUOTE_PENDING_TOO_LONG] input[name=threshold_days]", "0")
    page.click("[data-testid=form-QUOTE_PENDING_TOO_LONG] button")
    h.shot(page, "TC-15a_threshold_0_rejected", h.flash(page))
    page.fill("[data-testid=form-QUOTE_PENDING_TOO_LONG] input[name=threshold_days]", "31")
    page.click("[data-testid=form-QUOTE_PENDING_TOO_LONG] button")
    h.shot(page, "TC-15b_threshold_31_rejected", h.flash(page))
    page.fill("[data-testid=form-QUOTE_PENDING_TOO_LONG] input[name=threshold_days]", "1")
    page.click("[data-testid=form-QUOTE_PENDING_TOO_LONG] button")
    h.shot(page, "TC-15c_threshold_1_accepted", h.flash(page))

    # TC-17: thresholds 30 / 30 -> no alert panel
    for rule in ("QUOTE_PENDING_TOO_LONG", "REPAIR_TOO_LONG"):
        page.fill(f"[data-testid=form-{rule}] input[name=threshold_days]", "30")
        page.click(f"[data-testid=form-{rule}] button")
    page.goto(f"{h.BASE}/")
    h.shot(page, "TC-17_no_alert_panel", "alert panel shown=" + str(page.locator("[data-testid=alerts]").count() > 0))


SCENARIOS = [scenario_alerts]
