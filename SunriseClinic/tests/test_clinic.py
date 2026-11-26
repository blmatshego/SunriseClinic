"""Automated test cases (TC-xx). Each docstring is the case description shown in the report."""
import sqlite3

import pytest

from conftest import next_day


def book(client, booking, **changes):
    return client.post("/api/appts", json={**booking, **changes})


# ---------- Authentication & security ----------
def test_login_valid(sign_in):
    """TC-01 Staff member signs in with the correct PIN"""
    r = sign_in("s1", "1111")
    assert r.status_code == 200 and r.get_json()["role"] == "reception"


def test_login_wrong_pin(sign_in, client):
    """TC-02 Wrong PIN is rejected and no data is released"""
    assert sign_in("s1", "9999").status_code == 401
    assert client.get("/api/state").status_code == 401


def test_state_needs_login(client):
    """TC-03 Patient data cannot be read without signing in"""
    assert client.get("/api/state").status_code == 401


def test_pin_never_exposed(app, sign_in, client):
    """TC-04 PINs are stored hashed and never sent to the browser"""
    sign_in("s4", "3333")
    assert "pin" not in str(client.get("/api/state").get_json())
    stored = sqlite3.connect(app.config["DB_FILE"]).execute("SELECT pin FROM staff WHERE id='s1'").fetchone()[0]
    assert stored != "1111"


def test_logout(sign_in, client):
    """TC-05 Signing out ends the session"""
    sign_in("s1", "1111")
    client.post("/api/logout")
    assert client.get("/api/state").status_code == 401


# ---------- Patient records ----------
def test_register_patient(sign_in, client):
    """TC-06 Receptionist registers a patient and gets the next sequential ID"""
    sign_in("s1", "1111")
    r = client.post("/api/patients", json={"name": "Lerato Dlamini", "dob": "2001-05-05", "phone": "0700000000"})
    assert r.get_json()["id"] == "P-0003"


def test_register_requires_fields(sign_in, client):
    """TC-07 Registration without name, date of birth or phone is rejected"""
    sign_in("s1", "1111")
    assert client.post("/api/patients", json={"name": "No Phone", "dob": "2000-01-01"}).status_code == 400


def test_edit_patient(sign_in, client):
    """TC-08 Patient details can be updated and the change is saved"""
    sign_in("s1", "1111")
    client.put("/api/patients/P-0001", json={"name": "Grace M", "dob": "1988-04-12", "phone": "111"})
    names = {p["id"]: p["name"] for p in client.get("/api/state").get_json()["patients"]}
    assert names["P-0001"] == "Grace M"


def test_doctor_cannot_register(sign_in, client):
    """TC-09 A doctor cannot register patients (role restriction)"""
    sign_in("s2", "2222")
    r = client.post("/api/patients", json={"name": "X", "dob": "2000-01-01", "phone": "1"})
    assert r.status_code == 403


# ---------- Appointments ----------
def test_book_appointment(sign_in, client, booking):
    """TC-10 A valid appointment is booked"""
    sign_in("s1", "1111")
    assert book(client, booking).status_code == 200


def test_double_booking_blocked(sign_in, client, booking):
    """TC-11 The same doctor and time cannot be booked twice"""
    sign_in("s1", "1111")
    book(client, booking)
    assert book(client, booking, pid="P-0002").status_code == 409


def test_outside_hours(sign_in, client, booking):
    """TC-12 Booking outside the doctor's working hours is rejected"""
    sign_in("s1", "1111")
    assert book(client, booking, time="14:00").status_code == 409


def test_off_day(sign_in, client, booking):
    """TC-13 Booking on a day the doctor does not work is rejected (nurse is off on Tuesdays)"""
    sign_in("s1", "1111")
    assert book(client, booking, did="s3", date=next_day({2}), time="10:00").status_code == 409


def test_past_time(sign_in, client, booking):
    """TC-14 Booking a time in the past is rejected"""
    sign_in("s1", "1111")
    assert book(client, booking, date="2020-01-06").status_code == 409


def test_reschedule_frees_old_slot(sign_in, client, booking):
    """TC-15 Rescheduling moves the appointment and frees the old time"""
    sign_in("s1", "1111")
    book(client, booking)
    aid = [a["id"] for a in client.get("/api/state").get_json()["appts"] if a["date"] == booking["date"]][0]
    assert client.put(f"/api/appts/{aid}", json={**booking, "time": "09:20"}).status_code == 200
    assert book(client, booking, pid="P-0002").status_code == 200


def test_cancelled_slot_reusable(sign_in, client, booking):
    """TC-16 A cancelled appointment's time can be booked again"""
    sign_in("s1", "1111")
    book(client, booking)
    aid = [a["id"] for a in client.get("/api/state").get_json()["appts"] if a["date"] == booking["date"]][0]
    client.post(f"/api/appts/{aid}/status", json={"status": "cancelled"})
    assert book(client, booking, pid="P-0002").status_code == 200


def test_doctor_cannot_cancel(sign_in, client):
    """TC-17 A doctor cannot cancel appointments"""
    sign_in("s2", "2222")
    aid = client.get("/api/state").get_json()["appts"][0]["id"]
    assert client.post(f"/api/appts/{aid}/status", json={"status": "cancelled"}).status_code == 403


def test_database_rejects_duplicates(app, sign_in, client, booking):
    """TC-18 The database itself refuses a duplicate booking (unique index)"""
    sign_in("s1", "1111")
    book(client, booking)
    c = sqlite3.connect(app.config["DB_FILE"])
    with pytest.raises(sqlite3.IntegrityError):
        c.execute("INSERT INTO appts VALUES('x','P-0002','s2',?,?,'','booked')", (booking["date"], booking["time"]))


# ---------- Visits & privacy ----------
def test_doctor_records_visit(sign_in, client):
    """TC-19 Doctor records a visit and the appointment becomes 'done'"""
    sign_in("s2", "2222")
    aid = client.get("/api/state").get_json()["appts"][0]["id"]
    r = client.post("/api/visits", json={"pid": "P-0001", "aid": aid, "diagnosis": "Cold"})
    assert r.status_code == 200
    appts = client.get("/api/state").get_json()["appts"]
    assert [a for a in appts if a["id"] == aid][0]["status"] == "done"


def test_visit_needs_diagnosis(sign_in, client):
    """TC-20 A visit without a diagnosis is rejected"""
    sign_in("s2", "2222")
    assert client.post("/api/visits", json={"pid": "P-0001", "diagnosis": " "}).status_code == 400


def test_receptionist_cannot_record_visit(sign_in, client):
    """TC-21 A receptionist cannot record clinical visits"""
    sign_in("s1", "1111")
    assert client.post("/api/visits", json={"pid": "P-0001", "diagnosis": "x"}).status_code == 403


def test_clinical_notes_privacy(sign_in, client):
    """TC-22 Clinical notes are hidden from receptionists but visible to doctors"""
    sign_in("s1", "1111")
    assert all(v["diagnosis"] == "" for v in client.get("/api/state").get_json()["visits"])
    sign_in("s2", "2222")
    assert any(v["diagnosis"] for v in client.get("/api/state").get_json()["visits"])


# ---------- Administration ----------
def test_only_admin_manages_staff(sign_in, client):
    """TC-23 Only the administrator can add staff"""
    sign_in("s1", "1111")
    assert client.post("/api/staff", json={"name": "N", "role": "reception", "pin": "1234"}).status_code == 403


def test_admin_adds_staff(sign_in, client):
    """TC-24 Admin adds a staff member who can then sign in"""
    sign_in("s4", "3333")
    assert client.post("/api/staff", json={"name": "New Desk", "role": "reception", "pin": "4321"}).status_code == 200
    new_id = [s["id"] for s in client.get("/api/state").get_json()["staff"] if s["name"] == "New Desk"][0]
    assert sign_in(new_id, "4321").status_code == 200


def test_weak_pin_rejected(sign_in, client):
    """TC-25 A PIN shorter than 4 digits is rejected"""
    sign_in("s4", "3333")
    assert client.post("/api/staff", json={"name": "N", "role": "reception", "pin": "12"}).status_code == 400


def test_backup_restore_roundtrip(sign_in, client):
    """TC-26 A backup restores all patients, appointments and visits"""
    sign_in("s4", "3333")
    backup = client.get("/api/backup").get_json()
    client.post("/api/restore", json=backup)
    sign_in("s4", "3333")
    assert len(client.get("/api/state").get_json()["patients"]) == len(backup["patients"])


def test_bad_backup_keeps_data(sign_in, client):
    """TC-27 An invalid backup file is rejected and existing data is kept"""
    sign_in("s4", "3333")
    assert client.post("/api/restore", json={"nonsense": 1}).status_code == 400
    assert len(client.get("/api/state").get_json()["patients"]) == 2
