"""The web page itself and the one read endpoint that feeds every screen."""
from flask import Blueprint, current_app, jsonify, send_from_directory

from .auth import current_user, need, public
from .db import conn, rows

bp = Blueprint("pages", __name__)


@bp.get("/")
def index():
    return send_from_directory(current_app.static_folder, "index.html")


@bp.get("/api/state")
@need()
def state():
    """All data the signed-in role may see. Receptionists never receive clinical notes."""
    visits = rows("SELECT * FROM visits")
    if current_user()["role"] == "reception":
        for v in visits:
            v.update(diagnosis="", treatment="", notes="")
    return jsonify(staff=[public(s) for s in conn().execute("SELECT * FROM staff")],
                   patients=rows("SELECT * FROM patients ORDER BY id"),
                   appts=rows("SELECT * FROM appts"), visits=visits)
