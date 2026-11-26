"""Shared test setup. Every test gets a brand-new temporary database with the demo data.
At the end of a run the results are written to docs/test_results.md (used in the report)."""
import os
import sqlite3
from datetime import date, timedelta

import pytest

from clinic import create_app

RESULTS = []


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "DB_FILE": str(tmp_path / "test.db")})


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sign_in(client):
    """sign_in('s1','1111') signs in as that staff member and returns the response."""
    return lambda uid, pin: client.post("/api/login", json={"id": uid, "pin": pin})


def next_day(weekdays):
    """Next future date whose weekday (0=Sunday) is in `weekdays`, as 'YYYY-MM-DD'."""
    d = date.today() + timedelta(days=1)
    while (d.weekday() + 1) % 7 not in weekdays:
        d += timedelta(days=1)
    return str(d)


@pytest.fixture
def booking():
    """A valid booking request for Dr. Okoye (Mon-Fri 08:00-13:00) for patient P-0001."""
    return {"pid": "P-0001", "did": "s2", "date": next_day({1, 2, 3, 4, 5}), "time": "09:00", "reason": "Check-up"}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    report = (yield).get_result()
    if report.when == "call":
        RESULTS.append(((item.function.__doc__ or item.name).strip(), report.outcome))


def pytest_sessionfinish(session):
    os.makedirs("docs", exist_ok=True)
    lines = ["# Test results", "", "| Test case | Result |", "|---|---|"]
    lines += [f"| {doc} | {'PASS' if out == 'passed' else 'FAIL'} |" for doc, out in RESULTS]
    passed = sum(1 for _, o in RESULTS if o == "passed")
    lines += ["", f"**{passed} of {len(RESULTS)} passed.**"]
    open("docs/test_results.md", "w", encoding="utf-8").write("\n".join(lines) + "\n")
