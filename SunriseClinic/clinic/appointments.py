"""Booking, rescheduling and status changes for appointments."""
import sqlite3

from flask import Blueprint, jsonify, request

from .auth import current_user, error, need
from .db import conn, uid
from .rules import slot_error

bp = Blueprint("appointments", __name__, url_prefix="/api/appts")


@bp.post("")
@need("reception", "admin")
def book():
    d = request.get_json(force=True)
    if not conn().execute("SELECT 1 FROM patients WHERE id=?", (d.get("pid"),)).fetchone():
        return error("Unknown patient")
    problem = slot_error(conn(), d.get("did"), d.get("date"), d.get("time"))
    if problem:
        return error(problem, 409)
    try:
        conn().execute("INSERT INTO appts VALUES(?,?,?,?,?,?,'booked')",
                       (uid("a"), d["pid"], d["did"], d["date"], d["time"], d.get("reason", "")))
        conn().commit()
    except sqlite3.IntegrityError:          # two people booked at the same instant
        return error("That time was just taken. Pick another.", 409)
    return jsonify(ok=True)


@bp.put("/<aid>")
@need("reception", "admin")
def reschedule(aid):
    d = request.get_json(force=True)
    problem = slot_error(conn(), d.get("did"), d.get("date"), d.get("time"), ignore=aid)
    if problem:
        return error(problem, 409)
    conn().execute("UPDATE appts SET did=?,date=?,time=?,reason=? WHERE id=? AND status IN ('booked','arrived')",
                   (d["did"], d["date"], d["time"], d.get("reason", ""), aid))
    conn().commit()
    return jsonify(ok=True)


@bp.post("/<aid>/status")
@need()
def set_status(aid):
    """booked -> arrived -> done, or cancelled. Doctors may not cancel."""
    status = request.get_json(force=True).get("status")
    allowed = {"arrived", "done"} if current_user()["role"] == "doctor" else {"arrived", "done", "cancelled"}
    if status not in allowed:
        return error("Your role cannot set that status", 403)
    conn().execute("UPDATE appts SET status=? WHERE id=?", (status, aid))
    conn().commit()
    return jsonify(ok=True)
