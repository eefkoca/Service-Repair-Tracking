"""Database connection and clock helpers."""
import os
from datetime import datetime

import pymysql
from flask import current_app, g


def get_db():
    """One connection per HTTP request; each service call commits or rolls back."""
    if "db" not in g:
        cfg = current_app.config
        g.db = pymysql.connect(
            host=cfg["DB_HOST"],
            port=cfg["DB_PORT"],
            user=cfg["DB_USER"],
            password=cfg["DB_PASSWORD"],
            database=cfg["DB_NAME"],
            autocommit=False,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
        )
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def now():
    """Current time of the application.

    APP_CLOCK (for example "2026-12-09 12:00:00") fixes the clock so that the
    demo and the tests always start from the same conditions; without it the
    real system time is used.
    """
    fixed = current_app.config.get("APP_CLOCK") or os.environ.get("APP_CLOCK")
    if fixed:
        return datetime.strptime(fixed, "%Y-%m-%d %H:%M:%S")
    return datetime.now().replace(microsecond=0)
