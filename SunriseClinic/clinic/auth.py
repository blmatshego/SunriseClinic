"""Sign-in, sign-out and role checks."""
from functools import wraps

from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash

from .db import conn, rows

bp = Blueprint("auth", __name__, url_prefix="/api")


def error(message, code=400):
    return jsonify(error=message), code


def current_user():
    return conn().execute("SELECT * FROM staff WHERE id=?", (session.get("uid"),)).fetchone()


def public(staff_row):
    """Staff details that are safe to send to the browser (never the PIN hash)."""
    s = {k: staff_row[k] for k in ("id", "name", "role", "days", "start", "end")}
    s["days"] = [int(x) for x in (s["days"] or "").split(",") if x]
    return s


def need(*roles):
    """Decorator: the user must be signed in and (if roles are given) have one of those roles."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user:
                return error("Please sign in", 401)
            if roles and user["role"] not in roles:
                return error("Your role is not allowed to do this", 403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


@bp.get("/staff-list")
def staff_list():
    """Names only, for the sign-in dropdown."""
    return jsonify([{"id": r["id"], "name": r["name"], "role": r["role"]} for r in rows("SELECT * FROM staff")])


@bp.post("/login")
def login():
    data = request.get_json(force=True)
    s = conn().execute("SELECT * FROM staff WHERE id=?", (data.get("id"),)).fetchone()
    if not s or not check_password_hash(s["pin"], str(data.get("pin", ""))):
        return error("Incorrect PIN", 401)
    session.clear()
    session["uid"] = s["id"]
    session.permanent = True            # cookie lifetime = idle timeout (see config)
    return jsonify(public(s))


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify(ok=True)
