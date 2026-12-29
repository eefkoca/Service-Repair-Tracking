"""Business operations for FR-01..FR-08.

Every function takes an open connection, runs inside one transaction and
either commits or raises ServiceError (after a rollback). The database
constraints from the midterm schema stay the last line of defence: when MySQL
rejects a statement, the error is translated into a ServiceError message.
"""
import pymysql

OPEN_STATUSES = ("NEW", "ASSIGNED", "QUOTED", "IN_REPAIR", "REPAIRED")
CLOSED_STATUSES = ("RETURNED", "CLOSED_NO_REPAIR")
MAX_TEXT = 500
MAX_COST = 99999999.99  # DECIMAL(10,2)


class ServiceError(Exception):
    """A business rule rejected the operation; the message is shown to the user."""


def _fetch_one(cur, sql, args=()):
    cur.execute(sql, args)
    return cur.fetchone()


def _employee(cur, employee_id):
    return _fetch_one(cur, "SELECT employee_id, full_name, role FROM employee WHERE employee_id = %s",
                      (employee_id,))


def _request_for_update(cur, request_id):
    row = _fetch_one(cur, "SELECT * FROM service_request WHERE request_id = %s FOR UPDATE", (request_id,))
    if row is None:
        raise ServiceError(f"Service request {request_id} does not exist.")
    return row


def _run(conn, fn):
    """Run fn(cursor) in one transaction."""
    try:
        with conn.cursor() as cur:
            result = fn(cur)
        conn.commit()
        return result
    except ServiceError:
        conn.rollback()
        raise
    except pymysql.MySQLError:
        conn.rollback()
        raise


def _parse_cost(value, label):
    try:
        amount = round(float(str(value).replace(",", ".")), 2)
    except (TypeError, ValueError):
        raise ServiceError(f"{label} must be a number.")
    if amount < 0:
        raise ServiceError(f"{label} must not be negative (FR-03).")
    if amount > MAX_COST:
        raise ServiceError(f"{label} is too large.")
    return amount


# FR-01 -----------------------------------------------------------------------
def open_request(conn, device_id, problem, now):
    problem = (problem or "").strip()
    if not problem:
        raise ServiceError("The problem description must not be empty (FR-01).")
    if len(problem) > MAX_TEXT:
        raise ServiceError(f"The problem description must be at most {MAX_TEXT} characters.")

    def work(cur):
        if _fetch_one(cur, "SELECT device_id FROM device WHERE device_id = %s", (device_id,)) is None:
            raise ServiceError("Select a registered device (FR-01).")
        cur.execute(
            "INSERT INTO service_request (device_id, problem_description, status, opened_at) "
            "VALUES (%s, %s, 'NEW', %s)",
            (device_id, problem, now),
        )
        return cur.lastrowid

    return _run(conn, work)


# FR-02 -----------------------------------------------------------------------
def assign_technician(conn, request_id, coordinator_id, technician_id, now):
    def work(cur):
        req = _request_for_update(cur, request_id)
        if req["status"] != "NEW":
            raise ServiceError("Only a NEW request can be assigned (FR-02).")
        coordinator = _employee(cur, coordinator_id)
        if coordinator is None or coordinator["role"] != "COORDINATOR":
            raise ServiceError("Only a service coordinator can assign a request (FR-02).")
        try:
            cur.execute(
                "UPDATE service_request SET status = 'ASSIGNED', coordinator_id = %s, "
                "technician_id = %s, assigned_at = %s WHERE request_id = %s",
                (coordinator_id, technician_id, now, request_id),
            )
        except pymysql.err.IntegrityError as exc:
            # fk_request_technician: (technician_id, 'TECHNICIAN') must exist in employee
            if exc.args[0] == 1452:
                raise ServiceError("The selected employee is not a technician (FR-02).") from exc
            raise

    _run(conn, work)


# FR-03 -----------------------------------------------------------------------
def submit_quote(conn, request_id, technician_id, notes, labor_cost, parts_cost, now):
    notes = (notes or "").strip()
    if not notes:
        raise ServiceError("Inspection notes must not be empty (FR-03).")
    if len(notes) > MAX_TEXT:
        raise ServiceError(f"Inspection notes must be at most {MAX_TEXT} characters.")
    labor = _parse_cost(labor_cost, "Labour cost")
    parts = _parse_cost(parts_cost, "Parts cost")

    def work(cur):
        req = _request_for_update(cur, request_id)
        if req["technician_id"] != technician_id:
            raise ServiceError("Only the assigned technician can submit the quote (FR-03).")
        if req["status"] != "ASSIGNED":
            raise ServiceError("A quote can only be submitted for an ASSIGNED request (FR-03).")
        try:
            cur.execute(
                "INSERT INTO quote (request_id, inspection_notes, labor_cost, parts_cost, decision, quoted_at) "
                "VALUES (%s, %s, %s, %s, 'PENDING', %s)",
                (request_id, notes, labor, parts, now),
            )
        except pymysql.err.IntegrityError as exc:
            if exc.args[0] == 1062:  # uq_quote_request
                raise ServiceError("This request already has a quote (FR-03).") from exc
            raise
        quote_id = cur.lastrowid
        cur.execute("UPDATE service_request SET status = 'QUOTED' WHERE request_id = %s", (request_id,))
        return quote_id

    return _run(conn, work)


# FR-04, FR-05 ----------------------------------------------------------------
def decide_quote(conn, quote_id, decision, now):
    if decision not in ("ACCEPTED", "DECLINED"):
        raise ServiceError("The decision must be ACCEPTED or DECLINED (FR-04).")

    def work(cur):
        quote = _fetch_one(cur, "SELECT * FROM quote WHERE quote_id = %s FOR UPDATE", (quote_id,))
        if quote is None:
            raise ServiceError(f"Quote {quote_id} does not exist.")
        if quote["decision"] != "PENDING":
            raise ServiceError("The customer has already decided on this quote (FR-04).")
        _request_for_update(cur, quote["request_id"])
        cur.execute("UPDATE quote SET decision = %s, decided_at = %s WHERE quote_id = %s AND decision = 'PENDING'",
                    (decision, now, quote_id))
        if decision == "DECLINED":
            cur.execute(
                "UPDATE service_request SET status = 'CLOSED_NO_REPAIR', closed_at = %s WHERE request_id = %s",
                (now, quote["request_id"]),
            )
        return quote["request_id"]

    return _run(conn, work)


# FR-06 -----------------------------------------------------------------------
def start_repair(conn, request_id, technician_id, now):
    def work(cur):
        req = _request_for_update(cur, request_id)
        if req["technician_id"] != technician_id:
            raise ServiceError("Only the assigned technician can start the repair (FR-06).")
        quote = _fetch_one(cur, "SELECT quote_id FROM quote WHERE request_id = %s", (request_id,))
        if quote is None:
            raise ServiceError("A repair needs an ACCEPTED quote (FR-06).")
        try:
            # fk_repair_accepted_quote rejects a PENDING or DECLINED quote (ERROR 1452)
            cur.execute("INSERT INTO repair (quote_id, started_at) VALUES (%s, %s)", (quote["quote_id"], now))
        except pymysql.err.IntegrityError as exc:
            if exc.args[0] == 1452:
                raise ServiceError("A repair can only start after the quote is ACCEPTED (FR-06).") from exc
            if exc.args[0] == 1062:
                raise ServiceError("The repair for this quote has already started (FR-06).") from exc
            raise
        cur.execute("UPDATE service_request SET status = 'IN_REPAIR' WHERE request_id = %s", (request_id,))

    _run(conn, work)


# FR-07 -----------------------------------------------------------------------
def complete_repair(conn, request_id, technician_id, work_notes, now):
    work_notes = (work_notes or "").strip() or None
    if work_notes and len(work_notes) > MAX_TEXT:
        raise ServiceError(f"Work notes must be at most {MAX_TEXT} characters.")

    def work(cur):
        req = _request_for_update(cur, request_id)
        if req["technician_id"] != technician_id:
            raise ServiceError("Only the assigned technician can complete the repair (FR-07).")
        if req["status"] != "IN_REPAIR":
            raise ServiceError("Only a request IN_REPAIR can be completed (FR-07).")
        cur.execute(
            "UPDATE repair r JOIN quote q ON q.quote_id = r.quote_id "
            "SET r.completed_at = %s, r.work_notes = COALESCE(%s, r.work_notes) "
            "WHERE q.request_id = %s AND r.completed_at IS NULL",
            (now, work_notes, request_id),
        )
        cur.execute("UPDATE service_request SET status = 'REPAIRED' WHERE request_id = %s", (request_id,))

    _run(conn, work)


def record_return(conn, request_id, coordinator_id, now):
    def work(cur):
        coordinator = _employee(cur, coordinator_id)
        if coordinator is None or coordinator["role"] != "COORDINATOR":
            raise ServiceError("Only a service coordinator can record the device return (FR-07).")
        req = _request_for_update(cur, request_id)
        if req["status"] != "REPAIRED":
            raise ServiceError("Only a REPAIRED device can be returned (FR-07).")
        cur.execute("UPDATE service_request SET status = 'RETURNED', closed_at = %s WHERE request_id = %s",
                    (now, request_id))

    _run(conn, work)


# FR-08 and read models --------------------------------------------------------
def technician_open_requests(conn, technician_id):
    """Query 1 of the midterm (FR-08a)."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT sr.request_id, e.full_name AS technician, c.full_name AS customer, "
            "CONCAT(d.brand, ' ', d.model) AS device, sr.status, sr.opened_at, sr.assigned_at "
            "FROM service_request AS sr "
            "JOIN employee AS e ON e.employee_id = sr.technician_id "
            "JOIN device AS d ON d.device_id = sr.device_id "
            "JOIN customer AS c ON c.customer_id = d.customer_id "
            "WHERE sr.technician_id = %s "
            "AND sr.status IN ('NEW', 'ASSIGNED', 'QUOTED', 'IN_REPAIR', 'REPAIRED') "
            "ORDER BY sr.opened_at",
            (technician_id,),
        )
        return cur.fetchall()


def pending_quotes(conn, today):
    """Query 2 of the midterm (FR-08b); days are counted from the application clock."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT q.quote_id, sr.request_id, c.full_name AS customer, c.phone AS customer_phone, "
            "CONCAT(d.brand, ' ', d.model) AS device, e.full_name AS technician, q.total_amount, "
            "q.quoted_at, DATEDIFF(%s, q.quoted_at) AS days_waiting "
            "FROM quote AS q "
            "JOIN service_request AS sr ON sr.request_id = q.request_id "
            "JOIN device AS d ON d.device_id = sr.device_id "
            "JOIN customer AS c ON c.customer_id = d.customer_id "
            "JOIN employee AS e ON e.employee_id = sr.technician_id "
            "WHERE q.decision = 'PENDING' ORDER BY q.quoted_at",
            (today,),
        )
        return cur.fetchall()


def all_requests(conn):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT sr.request_id, sr.status, sr.opened_at, c.full_name AS customer, "
            "CONCAT(d.brand, ' ', d.model) AS device, t.full_name AS technician "
            "FROM service_request sr JOIN device d ON d.device_id = sr.device_id "
            "JOIN customer c ON c.customer_id = d.customer_id "
            "LEFT JOIN employee t ON t.employee_id = sr.technician_id "
            "ORDER BY sr.request_id DESC"
        )
        return cur.fetchall()


def request_detail(conn, request_id):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT sr.*, c.full_name AS customer, c.phone AS customer_phone, d.device_type, d.brand, d.model, "
            "d.serial_number, t.full_name AS technician, co.full_name AS coordinator "
            "FROM service_request sr JOIN device d ON d.device_id = sr.device_id "
            "JOIN customer c ON c.customer_id = d.customer_id "
            "LEFT JOIN employee t ON t.employee_id = sr.technician_id "
            "LEFT JOIN employee co ON co.employee_id = sr.coordinator_id "
            "WHERE sr.request_id = %s",
            (request_id,),
        )
        req = cur.fetchone()
        if req is None:
            return None, None, None
        cur.execute("SELECT * FROM quote WHERE request_id = %s", (request_id,))
        quote = cur.fetchone()
        repair = None
        if quote:
            cur.execute("SELECT * FROM repair WHERE quote_id = %s", (quote["quote_id"],))
            repair = cur.fetchone()
        return req, quote, repair


def devices(conn):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT d.device_id, c.full_name AS customer, d.device_type, d.brand, d.model, d.serial_number "
            "FROM device d JOIN customer c ON c.customer_id = d.customer_id ORDER BY c.full_name, d.device_id"
        )
        return cur.fetchall()


def employees(conn, role=None):
    with conn.cursor() as cur:
        if role:
            cur.execute("SELECT * FROM employee WHERE role = %s ORDER BY employee_id", (role,))
        else:
            cur.execute("SELECT * FROM employee ORDER BY employee_id")
        return cur.fetchall()


def status_counts(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT status, COUNT(*) AS n FROM service_request GROUP BY status")
        return {r["status"]: r["n"] for r in cur.fetchall()}
