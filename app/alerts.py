"""New module (final exam, Option 3): rule-based alerts. FR-09, FR-10, FR-11.

The rules and their thresholds are stored in table alert_rule. Alerts are not
stored: they are computed from the current data every time a page is loaded,
so they appear and disappear as soon as the data changes (FR-11).
"""
from .services import ServiceError

QUOTE_RULE = "QUOTE_PENDING_TOO_LONG"   # FR-09
REPAIR_RULE = "REPAIR_TOO_LONG"         # FR-10
MIN_DAYS, MAX_DAYS = 1, 30              # FR-11, also CHECK chk_alert_threshold


def load_rules(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT r.*, e.full_name AS updated_by_name FROM alert_rule r "
                    "LEFT JOIN employee e ON e.employee_id = r.updated_by ORDER BY r.rule_code DESC")
        return cur.fetchall()


def evaluate(conn, today):
    """Return the alerts that hold for the current data and date (oldest first)."""
    rules = {r["rule_code"]: r for r in load_rules(conn)}
    alerts = []
    with conn.cursor() as cur:
        rule = rules.get(QUOTE_RULE)
        if rule and rule["is_active"]:
            cur.execute(
                "SELECT q.quote_id, sr.request_id, c.full_name AS customer, c.phone, "
                "DATEDIFF(%s, q.quoted_at) AS days "
                "FROM quote q JOIN service_request sr ON sr.request_id = q.request_id "
                "JOIN device d ON d.device_id = sr.device_id JOIN customer c ON c.customer_id = d.customer_id "
                "WHERE q.decision = 'PENDING' AND DATEDIFF(%s, q.quoted_at) >= %s "
                "ORDER BY days DESC, q.quote_id",
                (today, today, rule["threshold_days"]),
            )
            for row in cur.fetchall():
                alerts.append({
                    "rule": QUOTE_RULE, "request_id": row["request_id"], "days": row["days"],
                    "threshold": rule["threshold_days"],
                    "text": (f"Quote {row['quote_id']} (request {row['request_id']}) has waited {row['days']} days "
                             f"for the decision of {row['customer']} ({row['phone']}); limit "
                             f"{rule['threshold_days']} days."),
                })
        rule = rules.get(REPAIR_RULE)
        if rule and rule["is_active"]:
            cur.execute(
                "SELECT sr.request_id, CONCAT(d.brand, ' ', d.model) AS device, t.full_name AS technician, "
                "DATEDIFF(%s, r.started_at) AS days "
                "FROM repair r JOIN quote q ON q.quote_id = r.quote_id "
                "JOIN service_request sr ON sr.request_id = q.request_id "
                "JOIN device d ON d.device_id = sr.device_id "
                "JOIN employee t ON t.employee_id = sr.technician_id "
                "WHERE r.completed_at IS NULL AND sr.status = 'IN_REPAIR' "
                "AND DATEDIFF(%s, r.started_at) >= %s "
                "ORDER BY days DESC, sr.request_id",
                (today, today, rule["threshold_days"]),
            )
            for row in cur.fetchall():
                alerts.append({
                    "rule": REPAIR_RULE, "request_id": row["request_id"], "days": row["days"],
                    "threshold": rule["threshold_days"],
                    "text": (f"Repair of request {row['request_id']} ({row['device']}, {row['technician']}) has been "
                             f"in progress for {row['days']} days; limit {rule['threshold_days']} days."),
                })
    return alerts


def parse_threshold(value):
    text = str(value if value is not None else "").strip()
    if not text.isdigit():
        raise ServiceError(f"The threshold must be a whole number of days from {MIN_DAYS} to {MAX_DAYS} (FR-11).")
    days = int(text)
    if not MIN_DAYS <= days <= MAX_DAYS:
        raise ServiceError(f"The threshold must be a whole number of days from {MIN_DAYS} to {MAX_DAYS} (FR-11).")
    return days


def update_threshold(conn, rule_code, value, actor, now):
    if actor is None or actor["role"] != "COORDINATOR":
        raise ServiceError("Only a service coordinator can change alert thresholds (FR-11).")
    days = parse_threshold(value)
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE alert_rule SET threshold_days = %s, updated_at = %s, updated_by = %s WHERE rule_code = %s",
                (days, now, actor["employee_id"], rule_code),
            )
            if cur.rowcount == 0:
                cur.execute("SELECT 1 FROM alert_rule WHERE rule_code = %s", (rule_code,))
                if cur.fetchone() is None:
                    raise ServiceError(f"Unknown alert rule {rule_code}.")
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return days
