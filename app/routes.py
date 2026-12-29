"""HTTP routes. There is no login (out of scope in the requirements): the user
picks which employee they are acting as, and each action checks that role."""
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from . import alerts as alert_module
from . import services as svc
from .db import get_db, now

bp = Blueprint("main", __name__)


@bp.before_app_request
def load_actor():
    if request.endpoint == "static":  # static review F-4: no database work for CSS files
        return
    conn = get_db()
    staff = svc.employees(conn)
    g.staff = staff
    actor_id = session.get("actor_id", 1)
    g.actor = next((e for e in staff if e["employee_id"] == actor_id), staff[0] if staff else None)
    g.now = now()
    g.alerts = alert_module.evaluate(conn, g.now.date())  # FR-11: re-evaluated on every page load


@bp.app_context_processor
def inject():
    return {"actor": g.get("actor"), "staff": g.get("staff", []), "clock": g.get("now"),
            "alerts": g.get("alerts", [])}


def _int_field(name):
    try:
        return int(request.form.get(name, ""))
    except ValueError:
        return None


def _do(action, ok_message, target):
    try:
        action()
        flash(ok_message, "ok")
    except svc.ServiceError as exc:
        flash(str(exc), "error")
    return redirect(target)


@bp.post("/act-as")
def act_as():
    actor_id = _int_field("employee_id")
    if actor_id:
        session["actor_id"] = actor_id
    return redirect(request.form.get("next") or url_for("main.dashboard"))


@bp.get("/")
def dashboard():
    conn = get_db()
    return render_template(
        "dashboard.html",
        requests=svc.all_requests(conn),
        counts=svc.status_counts(conn),
    )


@bp.route("/requests/new", methods=["GET", "POST"])
def new_request():
    conn = get_db()
    if request.method == "POST":
        try:
            request_id = svc.open_request(conn, _int_field("device_id"), request.form.get("problem"), g.now)
            flash(f"Service request {request_id} opened with status NEW.", "ok")
            return redirect(url_for("main.request_page", request_id=request_id))
        except svc.ServiceError as exc:
            flash(str(exc), "error")
    return render_template("new_request.html", devices=svc.devices(conn), form=request.form)


@bp.get("/requests/<int:request_id>")
def request_page(request_id):
    conn = get_db()
    req, quote, repair = svc.request_detail(conn, request_id)
    if req is None:
        abort(404)
    return render_template(
        "request.html", req=req, quote=quote, repair=repair,
        technicians=svc.employees(conn, "TECHNICIAN"),
    )


@bp.post("/requests/<int:request_id>/assign")
def assign(request_id):
    target = url_for("main.request_page", request_id=request_id)
    return _do(lambda: svc.assign_technician(get_db(), request_id, g.actor["employee_id"],
                                             _int_field("technician_id"), g.now),
               "Technician assigned; status is now ASSIGNED.", target)


@bp.post("/requests/<int:request_id>/quote")
def quote(request_id):
    target = url_for("main.request_page", request_id=request_id)
    f = request.form
    return _do(lambda: svc.submit_quote(get_db(), request_id, g.actor["employee_id"], f.get("notes"),
                                        f.get("labor_cost"), f.get("parts_cost"), g.now),
               "Quote submitted; status is now QUOTED.", target)


@bp.post("/quotes/<int:quote_id>/decide")
def decide(quote_id):
    decision = request.form.get("decision")
    target = request.form.get("next") or url_for("main.dashboard")
    return _do(lambda: svc.decide_quote(get_db(), quote_id, decision, g.now),
               f"Customer decision recorded: {decision}.", target)


@bp.post("/requests/<int:request_id>/start")
def start(request_id):
    target = url_for("main.request_page", request_id=request_id)
    return _do(lambda: svc.start_repair(get_db(), request_id, g.actor["employee_id"], g.now),
               "Repair started; status is now IN_REPAIR.", target)


@bp.post("/requests/<int:request_id>/complete")
def complete(request_id):
    target = url_for("main.request_page", request_id=request_id)
    return _do(lambda: svc.complete_repair(get_db(), request_id, g.actor["employee_id"],
                                           request.form.get("work_notes"), g.now),
               "Repair completed; status is now REPAIRED.", target)


@bp.post("/requests/<int:request_id>/return")
def device_return(request_id):
    target = url_for("main.request_page", request_id=request_id)
    return _do(lambda: svc.record_return(get_db(), request_id, g.actor["employee_id"], g.now),
               "Device return recorded; status is now RETURNED.", target)


@bp.get("/technicians/<int:technician_id>/open")
def technician_open(technician_id):
    conn = get_db()
    tech = next((e for e in g.staff if e["employee_id"] == technician_id and e["role"] == "TECHNICIAN"), None)
    if tech is None:
        abort(404)
    rows = svc.technician_open_requests(conn, technician_id)
    return render_template("technician_open.html", tech=tech, rows=rows,
                           technicians=svc.employees(conn, "TECHNICIAN"))


@bp.get("/quotes/pending")
def quotes_pending():
    rows = svc.pending_quotes(get_db(), g.now.date())
    return render_template("pending_quotes.html", rows=rows)


@bp.route("/alerts/settings", methods=["GET", "POST"])
def alert_settings():
    """FR-11: coordinators change the alert thresholds (1-30 days)."""
    conn = get_db()
    if request.method == "POST":
        try:
            days = alert_module.update_threshold(conn, request.form.get("rule_code"), request.form.get("threshold_days"),
                                                 g.actor, g.now)
            flash(f"Threshold of {request.form.get('rule_code')} set to {days} days.", "ok")
        except svc.ServiceError as exc:
            flash(str(exc), "error")
        return redirect(url_for("main.alert_settings"))
    return render_template("alert_settings.html", rules=alert_module.load_rules(conn))
