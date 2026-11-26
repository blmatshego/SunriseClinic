"""Clinical visit records (doctors and admin only)."""
from datetime import date

from flask import Blueprint, jsonify, request

from .auth import current_user, error, need
from .db import conn, uid

bp = Blueprint("visits", __name__, url_prefix="/api/visits")


@bp.post("")
@need("doctor", "admin")
def record():
    d, user = request.get_json(force=True), current_user()
    if not str(d.get("diagnosis", "")).strip():
        return error("Diagnosis is required")
    did = user["id"]
    if d.get("aid"):                                    # finishing a booked appointment
        appt = conn().execute("SELECT did FROM appts WHERE id=?", (d["aid"],)).fetchone()
        if appt and user["role"] == "admin":
            did = appt["did"]
        conn().execute("UPDATE appts SET status='done' WHERE id=?", (d["aid"],))
    conn().execute("INSERT INTO visits VALUES(?,?,?,?,?,?,?)",
                   (uid("v"), d["pid"], did, str(date.today()), d["diagnosis"], d.get("treatment", ""), d.get("notes", "")))
    conn().commit()
    return jsonify(ok=True)
