# University Equipment Inventory, Reservation, and Borrowing Management System

Capstone Project 2. A Django + DRF + PostgreSQL back end with a Valex (Tailwind/Preline) web
administration UI, and a Flutter Android client that talks to the same REST API.

| Part | Stack | Folder |
|---|---|---|
| Web admin + API | Django 6.1, DRF 3.18, drf-spectacular, PostgreSQL 16 | `backend/` |
| Mobile app | Flutter 3.50 / Dart 3.14 (Provider, http, secure storage, mobile_scanner) | `mobile/` |
| Documentation | Markdown | `docs/` |

Roles: **Administrator**, **Custodian** (limited to assigned locations), **Borrower**.

## Features
- Equipment registry with categories, locations, condition vs. status, photos, QR code generation, printable label, QR lookup
- Reservations with state machine (Pending, Approved, Rejected, Cancelled, Ready for Issuance, Issued, Completed)
- Double-booking prevention: interval-overlap quantity check inside a transaction with `SELECT ... FOR UPDATE`
- Approval/rejection (mandatory rejection reason, no self-approval), issuance, return processing with damage handling
- Overdue detection (`check_overdue` command and on-read sync), return reminders
- Persisted in-app notifications (web + mobile), dashboard KPIs, reports with CSV export, immutable audit log, system settings
- Swagger UI at `/api/docs/`, ReDoc at `/api/redoc/`, schema at `/api/schema/`

## Quick start (Windows)

```powershell
cd university-equipment-system\backend
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env          # then edit DB_PASSWORD and DJANGO_SECRET_KEY
```

Create the database (PostgreSQL 16 must be running; see `docs/installation-and-apk.md`):

```powershell
venv\Scripts\python.exe create_postgres_db.py
venv\Scripts\python.exe manage.py migrate
venv\Scripts\python.exe manage.py seed_demo_data
venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

Open http://127.0.0.1:8000/ (web) and http://127.0.0.1:8000/api/docs/ (Swagger).

Demo accounts (created by `seed_demo_data`, development only):

| Role | Username | Password |
|---|---|---|
| Administrator | `admin` | `Admin@12345` |
| Custodian (Engineering) | `custodian_eng` | `Custodian@123` |
| Custodian (Science) | `custodian_sci` | `Custodian@123` |
| Borrower | `borrower1`, `borrower2`, `borrower3` | `Borrower@123` |

Change or remove these accounts before any real deployment.

## Run the mobile app

```powershell
cd university-equipment-system\mobile
flutter pub get
flutter run -d chrome                       # web smoke test, API at http://127.0.0.1:8000/api
flutter run --dart-define=API_BASE=http://<PC-LAN-IP>:8000/api   # physical Android device
```

The Android emulator reaches the host at `http://10.0.2.2:8000/api` (default on Android).
Building an APK requires the Android SDK: see `docs/installation-and-apk.md`.

## Tests

```powershell
cd backend;  venv\Scripts\python.exe manage.py test              # 21 Django tests (PostgreSQL)
cd backend;  venv\Scripts\python.exe e2e_live_test.py            # live API E2E (server must be running)
cd backend;  venv\Scripts\python.exe smoke_web_pages.py          # every web page by role
cd mobile;   flutter analyze; flutter test                       # 18 Flutter tests
```

Results are recorded in `docs/test-results.md`.

## Documentation index
`docs/problem-scope-objectives.md`, `srs.md`, `use-cases.md`, `architecture.md`,
`erd-and-data-dictionary.md`, `api.md`, `test-results.md`, `installation-and-apk.md`,
`user-manual.md`, `requirements-checklist.md`.

## Known limitations
- No Android SDK on the development PC, so no APK has been built here; the Flutter code is verified by analyzer, unit/widget tests and web-runtime; camera QR scanning is untested on a physical device.
- Email/SMS delivery is out of scope: notifications are in-app only.
