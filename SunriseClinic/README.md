# Sunrise Community Clinic: Appointment & Patient Records System

A simple digital system for a small community clinic. It replaces paper registers with
patient registration, appointment scheduling, doctor availability, visit history and
daily reports. It runs **locally and offline** on one computer.

**Technology:** Python 3.9+ · Flask · SQLite · HTML/CSS/JavaScript

## Quick start

```
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** (it opens automatically). On Windows you can also double-click `run.bat`.

## Login details (demo PINs)

Choose the name from the dropdown on the sign-in page, then type the PIN.

| Name in dropdown | Role | PIN |
|---|---|---|
| Front Desk | Receptionist | **1111** |
| Dr. Amina Okoye | Doctor | **2222** |
| Nurse Daniel Reyes | Nurse | **2222** |
| Clinic Admin | Administrator | **3333** |

These are demo PINs for assessment only. The administrator can change any PIN under **Staff & backup → Edit**.

## What each role can do

| Role | Permissions |
|---|---|
| Receptionist | Register and edit patients; book, reschedule and cancel appointments; check patients in. Cannot see clinical notes. |
| Doctor / Nurse | View their schedule and all patients; record visits, diagnosis and notes. |
| Administrator | Everything above, plus manage staff, working days and hours, PINs, backup and restore. |

## Suggested walkthrough for the marker
1. Sign in as **Front Desk (1111)**. Click **+ Register patient**, then **+ Book appointment** and pick a free time slot.
2. On the schedule, click **Check in** for that patient.
3. Sign out and sign in as **Dr. Amina Okoye (2222)**. Click **Start visit**, enter a diagnosis and save.
4. Open the patient's record to see the visit history. Notes are visible to doctors only.
5. Sign in as **Clinic Admin (3333)** and open **Staff & backup** to see availability and backup.
6. Use **Print report** on the schedule to print the daily appointments report.

## Features
- **Patient records:** register, search (name, ID or phone), edit, view visit history
- **Appointments:** 20-minute slots based on each doctor's working days and hours
- **No double-booking:** enforced by the server and by a database rule
- **Daily report:** appointments, waiting, seen and cancelled, printable
- **Roles and privacy:** clinical notes are hidden from receptionists
- **Security basics:** hashed PINs, 10-minute idle sign-out, local-only server
- **Backup and restore** of all data (administrator)

## How to run (full steps)

1. Install **Python 3.9 or newer** from https://www.python.org/downloads/
   (on Windows, tick **"Add python.exe to PATH"** during installation).
2. Download or clone this repository and open a terminal in its folder.
3. Run `pip install -r requirements.txt`, then `python app.py`.
4. Open **http://127.0.0.1:5000** if the browser does not open by itself.
5. Press `Ctrl+C` in the terminal to stop the server.

The database (`clinic.db`) is created automatically on first run with the demo staff and two sample patients.

## Running the tests

```
pip install -r requirements-dev.txt
python -m pytest -v
```

There are 27 automated test cases (TC-01 to TC-27). Results are written to `docs/test_results.md`.

## Project structure

| Path | Purpose |
|---|---|
| `app.py` | Starts the server |
| `clinic/__init__.py` | Creates the app: settings, secret key, modules |
| `clinic/db.py` | SQLite connection, tables, demo data |
| `clinic/rules.py` | Business rules (slot checks, patient IDs) |
| `clinic/auth.py` | Sign-in, sign-out, role checks |
| `clinic/patients.py`, `appointments.py`, `visits.py`, `admin.py` | One module per feature |
| `clinic/pages.py` | Serves the page and the data feed |
| `static/` | Front end: `index.html`, `css/style.css`, `js/app.js`, `js/api.js` |
| `tests/` | Automated tests |
| `tools/make_source_pdf.py` | Builds `docs/source_code.pdf` |
| `docs/` | Test results, source-code PDF, screenshots |

## Troubleshooting
- **Port 5000 already in use:** close the other program using it, then run again.
- **"No module named flask":** run `pip install -r requirements.txt`.
- **Wrong PIN or locked out of the admin account:** stop the server, delete `clinic.db` and `clinic.db.key`, and start again. This restores the demo data and PINs above.

## Limitations
- Designed for one clinic computer on a local network; not hardened for the public internet.
- The database file is not encrypted, so protect the computer itself.
- There is no lockout after repeated wrong PINs.