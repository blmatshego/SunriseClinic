"""Administrator tools: manage staff, download and restore backups."""
import json
from datetime import date

from flask import Blueprint, Response, jsonify, request, session
from werkzeug.security import generate_password_hash

from .auth import error, need
from .db import TABLES, conn, rows, uid
from .rules import ROLES

bp = Blueprint("admin", __name__, url_prefix="/api")


@bp.route("/staff", methods=["POST"])
@bp.route("/staff/<sid>", methods=["PUT"])
@need("admin")
def save_staff(sid=None):
    d = request.get_json(force=True)
    role = d.get("role")
    if role not in ROLES or not str(d.get("name", "")).strip():
        return error("Name and role are required")
    days = ",".join(str(x) for x in d.get("days", [])) if role == "doctor" else ""
    pin = str(d.get("pin") or "")
    if pin and (len(pin) < 4 or not pin.isdigit()):
        return error("PIN must be at least 4 digits")
    if sid:
        conn().execute("UPDATE staff SET name=?,role=?,days=?,start=?,end=? WHERE id=?",
                       (d["name"], role, days, d.get("start"), d.get("end"), sid))
        if pin:
            conn().execute("UPDATE staff SET pin=? WHERE id=?", (generate_password_hash(pin), sid))
    else:
        if not pin:
            return error("A PIN is required for new staff")
        conn().execute("INSERT INTO staff VALUES(?,?,?,?,?,?,?)",
                       (uid("s"), d["name"], role, generate_password_hash(pin), days, d.get("start"), d.get("end")))
    conn().commit()
    return jsonify(ok=True)


@bp.get("/backup")
@need("admin")
def backup():
    data = json.dumps({t: rows(f"SELECT * FROM {t}") for t in TABLES})
    return Response(data, mimetype="application/json",
                    headers={"Content-Disposition": f"attachment; filename=clinic-backup-{date.today()}.json"})


@bp.post("/restore")
@need("admin")
def restore():
    """Replace all data from a backup file. All-or-nothing: any problem rolls back."""
    data, c = request.get_json(force=True), conn()
    try:
        for t in reversed(TABLES):
            c.execute(f"DELETE FROM {t}")
        for t in TABLES:
            cols = [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
            for r in data[t]:
                c.execute(f"INSERT INTO {t}({','.join(cols)}) VALUES({','.join('?' * len(cols))})",
                          [r.get(k) for k in cols])
        c.commit()
    except Exception:
        c.rollback()
        return error("That file is not a valid backup")
    session.clear()
    return jsonify(ok=True)
