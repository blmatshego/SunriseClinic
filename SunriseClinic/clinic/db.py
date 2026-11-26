"""Database layer: one SQLite connection per request, the schema, and first-run demo data."""
import secrets
import sqlite3
from datetime import date, timedelta

from flask import current_app, g
from werkzeug.security import generate_password_hash

SCHEMA = """
CREATE TABLE IF NOT EXISTS staff(id TEXT PRIMARY KEY, name TEXT NOT NULL, role TEXT NOT NULL,
  pin TEXT NOT NULL, days TEXT DEFAULT '', start TEXT, end TEXT);
CREATE TABLE IF NOT EXISTS patients(id TEXT PRIMARY KEY, name TEXT NOT NULL, dob TEXT NOT NULL,
  gender TEXT, phone TEXT NOT NULL, address TEXT, emergency TEXT, notes TEXT);
CREATE TABLE IF NOT EXISTS appts(id TEXT PRIMARY KEY, pid TEXT NOT NULL REFERENCES patients(id),
  did TEXT NOT NULL REFERENCES staff(id), date TEXT NOT NULL, time TEXT NOT NULL, reason TEXT,
  status TEXT NOT NULL DEFAULT 'booked');
CREATE TABLE IF NOT EXISTS visits(id TEXT PRIMARY KEY, pid TEXT NOT NULL REFERENCES patients(id),
  did TEXT NOT NULL REFERENCES staff(id), date TEXT NOT NULL, diagnosis TEXT, treatment TEXT, notes TEXT);
-- Safety net: the database itself refuses two active bookings for one doctor at one time.
CREATE UNIQUE INDEX IF NOT EXISTS no_double_booking ON appts(did, date, time) WHERE status != 'cancelled';
"""
TABLES = ["staff", "patients", "appts", "visits"]     # parents first (used by backup/restore)


def uid(prefix):
    return prefix + secrets.token_hex(4)


def conn():
    """The connection for the current request (opened on first use)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DB_FILE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_exc=None):
    c = g.pop("db", None)
    if c:
        c.close()


def rows(sql, *args):
    """Run a SELECT and return a list of dicts."""
    return [dict(r) for r in conn().execute(sql, args)]


def init_db(app):
    """Create tables; on first run add demo staff and patients."""
    c = sqlite3.connect(app.config["DB_FILE"])
    c.executescript(SCHEMA)
    if not c.execute("SELECT 1 FROM staff").fetchone():
        h = generate_password_hash
        c.executemany("INSERT INTO staff VALUES(?,?,?,?,?,?,?)", [
            ("s1", "Front Desk", "reception", h("1111"), "", None, None),
            ("s2", "Dr. Amina Okoye", "doctor", h("2222"), "1,2,3,4,5", "08:00", "13:00"),
            ("s3", "Nurse Daniel Reyes", "doctor", h("2222"), "1,3,5", "09:00", "16:00"),
            ("s4", "Clinic Admin", "admin", h("3333"), "", None, None)])
        c.executemany("INSERT INTO patients VALUES(?,?,?,?,?,?,?,?)", [
            ("P-0001", "Grace Mwangi", "1988-04-12", "Female", "0712 345 678", "12 Palm Road", "John Mwangi 0711 222 333", "Allergic to penicillin"),
            ("P-0002", "Samuel Ortiz", "1962-09-30", "Male", "0722 111 909", "4 Hill Lane", "Rosa Ortiz 0733 444 555", "")])
        c.execute("INSERT INTO appts VALUES(?,?,?,?,?,?,?)", (uid("a"), "P-0001", "s2", str(date.today()), "08:20", "Follow-up", "booked"))
        c.execute("INSERT INTO visits VALUES(?,?,?,?,?,?,?)", (uid("v"), "P-0001", "s2", str(date.today() - timedelta(14)), "Seasonal flu", "Rest, fluids, paracetamol", "Fever 38.2C, improving."))
        c.commit()
    c.close()
