"""Sunrise Community Clinic - application factory."""
import os
import secrets
from datetime import timedelta

from flask import Flask

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def create_app(test_config=None):
    """Build the Flask app. Tests pass test_config (e.g. a temporary DB_FILE)."""
    app = Flask(__name__, static_folder=os.path.join(BASE, "static"))
    app.config.update(
        DB_FILE=os.path.join(BASE, "clinic.db"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=10),   # auto sign-out when idle
    )
    if test_config:
        app.config.update(test_config)

    # The secret key signs the login cookie; generated once and stored beside the database.
    key_file = app.config["DB_FILE"] + ".key"
    if not os.path.exists(key_file):
        with open(key_file, "w") as f:
            f.write(secrets.token_hex(32))
    app.secret_key = open(key_file).read()

    from . import admin, appointments, auth, db, pages, patients, visits
    app.teardown_appcontext(db.close_db)
    for module in (pages, auth, patients, appointments, visits, admin):
        app.register_blueprint(module.bp)
    db.init_db(app)
    return app
