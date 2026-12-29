"""Technical Service and Repair Tracking System - web application (SE 342 final)."""
import os

from flask import Flask

from . import db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-not-a-secret"),
        DB_HOST=os.environ.get("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.environ.get("DB_PORT", "3306")),
        DB_USER=os.environ.get("DB_USER", "root"),
        DB_PASSWORD=os.environ.get("DB_PASSWORD", ""),
        DB_NAME=os.environ.get("DB_NAME", "service_tracking"),
        APP_CLOCK=os.environ.get("APP_CLOCK"),
    )
    if test_config:
        app.config.update(test_config)

    app.teardown_appcontext(db.close_db)

    from .routes import bp
    app.register_blueprint(bp)
    return app
