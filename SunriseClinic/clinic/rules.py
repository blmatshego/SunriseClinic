"""Business rules. Pure functions that take a database connection, so they are easy to test."""
from datetime import datetime

SLOT_MINUTES = 20          # length of every appointment slot
ROLES = ("reception", "doctor", "admin")


def minutes(hhmm):
    """'09:40' -> 580 (minutes since midnight)."""
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def parse_days(text):
    """Stored as '1,2,3' (0=Sunday ... 6=Saturday) -> [1, 2, 3]."""
    return [int(x) for x in (text or "").split(",") if x]


def next_patient_id(conn):
    """Sequential patient numbers: P-0001, P-0002, ..."""
    count = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    return "P-%04d" % (count + 1)


def slot_error(conn, did, day, time, ignore=None):
    """Return a message if the doctor cannot take this slot, or None if it is valid.
    Checks: doctor exists, valid date/time, not in the past, working day,
    inside working hours on a slot boundary, and not already booked."""
    s = conn.execute("SELECT * FROM staff WHERE id=? AND role='doctor'", (did,)).fetchone()
    if not s:
        return "Choose a doctor or nurse"
    try:
        when = datetime.strptime(f"{day} {time}", "%Y-%m-%d %H:%M")
    except (ValueError, TypeError):
        return "Invalid date or time"
    if when < datetime.now():
        return "That time has passed"
    if (when.weekday() + 1) % 7 not in parse_days(s["days"]):   # Python Mon=0, our Sun=0
        return "The doctor is off that day"
    m, start, end = minutes(time), minutes(s["start"]), minutes(s["end"])
    if m < start or m + SLOT_MINUTES > end or (m - start) % SLOT_MINUTES:
        return "Outside working hours"
    clash = conn.execute(
        "SELECT 1 FROM appts WHERE did=? AND date=? AND time=? AND status!='cancelled' AND id IS NOT ?",
        (did, day, time, ignore)).fetchone()
    if clash:
        return "That time was just taken. Pick another."
    return None
