"""Create the service_tracking database from the SQL files.

Usage:  python scripts/init_db.py            (schema.sql + seed.sql)
        python scripts/init_db.py --no-seed  (schema only)

Connection settings come from the same environment variables as the
application: DB_HOST, DB_PORT, DB_USER, DB_PASSWORD (see README).
The SQL files can also be run directly in MySQL Workbench or with the
mysql command-line client; this script only saves typing.
"""
import os
import sys

import pymysql

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SQL_DIR = os.path.join(ROOT, "sql")


def _strip_comment(line):
    """Remove a '-- ' comment that is not inside a quoted string."""
    in_quote = False
    i = 0
    while i < len(line):
        ch = line[i]
        if ch == "'":
            in_quote = not in_quote
        elif not in_quote and line.startswith("-- ", i) or (not in_quote and line[i:].rstrip() == "--"):
            return line[:i]
        i += 1
    return line


def split_statements(text):
    """Split a MySQL script into statements, honouring DELIMITER lines."""
    delimiter = ";"
    statements, buf = [], []
    for raw in text.splitlines():
        stripped = raw.strip()
        if stripped.upper().startswith("DELIMITER "):
            delimiter = stripped.split(None, 1)[1]
            continue
        line = _strip_comment(raw)
        if not line.strip():
            continue
        buf.append(line)
        if line.rstrip().endswith(delimiter):
            stmt = "\n".join(buf).rstrip()
            stmt = stmt[: -len(delimiter)].strip()
            if stmt:
                statements.append(stmt)
            buf = []
    tail = "\n".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def connect_server():
    return pymysql.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
        autocommit=True,
        charset="utf8mb4",
    )


def run_file(conn, name):
    path = os.path.join(SQL_DIR, name)
    with open(path, encoding="utf-8") as fh:
        statements = split_statements(fh.read())
    with conn.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)
    return len(statements)


def init_db(seed=True):
    conn = connect_server()
    try:
        count = run_file(conn, "schema.sql")
        if seed:
            count += run_file(conn, "seed.sql")
    finally:
        conn.close()
    return count


if __name__ == "__main__":
    n = init_db(seed="--no-seed" not in sys.argv)
    print(f"service_tracking created: {n} statements executed without errors")
