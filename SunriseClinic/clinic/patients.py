"""Patient registration and editing."""
from flask import Blueprint, jsonify, request

from .auth import error, need
from .db import conn
from .rules import next_patient_id

bp = Blueprint("patients", __name__, url_prefix="/api/patients")
FIELDS = ("name", "dob", "gender", "phone", "address", "emergency", "notes")


def read_patient():
    """Clean the submitted form; return None if a required field is missing."""
    data = request.get_json(force=True)
    out = {k: str(data.get(k) or "").strip() for k in FIELDS}
    return out if out["name"] and out["dob"] and out["phone"] else None


@bp.post("")
@need("reception", "admin")
def add():
    d = read_patient()
    if not d:
        return error("Name, date of birth and phone are required")
    d["id"] = next_patient_id(conn())
    conn().execute("INSERT INTO patients(id,name,dob,gender,phone,address,emergency,notes) "
                   "VALUES(:id,:name,:dob,:gender,:phone,:address,:emergency,:notes)", d)
    conn().commit()
    return jsonify(id=d["id"])


@bp.put("/<pid>")
@need("reception", "admin")
def edit(pid):
    d = read_patient()
    if not d:
        return error("Name, date of birth and phone are required")
    conn().execute("UPDATE patients SET name=:name,dob=:dob,gender=:gender,phone=:phone,"
                   "address=:address,emergency=:emergency,notes=:notes WHERE id=:id", {**d, "id": pid})
    conn().commit()
    return jsonify(id=pid)
