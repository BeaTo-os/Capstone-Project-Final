# Student Document Request, Processing, and Release Management System

Capstone **Project 5**. Students request academic documents (`COE`, `COG`, `TOR`) in Flutter. Administrators manage the catalog, user accounts, and request triage/assignment. Assigned records personnel verify requirements, handle return-for-corrections, process requests, mark them ready, and record immutable release transactions in the Valex Django web office and Flutter staff screens. All records persist in PostgreSQL 16 and expose authenticated REST APIs via Django REST Framework.

This system **does not generate official COE, COG, or TOR documents** and includes **no payment or billing modules**. It manages document requests, uploaded requirements, verification, processing, status tracking, and release records.

## Stack

| Layer | Technology |
| --- | --- |
| Backend | Python 3.14, Django 6.1.3, DRF 3.18.3, Token Auth, PostgreSQL 16 (`127.0.0.1:5433`) |
| Web Office | Django Templates + **Valex** (Tailwind CSS) + ApexCharts |
| Mobile App | Flutter 3.50.0 (Dart) — Android & Chrome Web lab target |
| API Docs | OpenAPI 3.0 (`/api/schema/`) & Swagger UI (`/api/docs/`) |
| Verification | Django `manage.py test`, `flutter analyze`, `flutter test`, Live E2E Script |

## User Roles

- **Student (`student`)** — Register/login, update profile, browse document catalog & guidelines, submit requests, upload/replace attachments, resubmit returned requests, track status/history, and read notifications.
- **Records Personnel (`staff`)** — View assigned queue, preview attachments, verify requirement checks, approve to processing, return for corrections, reject with reason, log processing notes, mark ready with instructions, and record permanent releases.
- **Administrator (`admin`)** — Manage document catalog & requirements, manage student & staff accounts, review all requests, assign `Submitted` requests to Records Personnel, and monitor dashboards, release records, and reports.

## Server-Enforced Workflow

`Submitted -> Under Verification -> For Processing -> Ready for Release -> Released`

- **Return for Corrections:** `Under Verification -> Submitted` (`awaiting_student_correction = True`), allowing the student to replace attachments and tap **Resubmit** back to `Under Verification`.
- **Rejection:** Allowed from `Submitted`, `Under Verification`, or `For Processing` with a mandatory rejection reason.

## Quick Start (Windows)

1. Start PostgreSQL 16 and Django:

```bat
student-document-system\backend\start_backend.bat
```

2. Copy Valex static assets once (if `backend\static\valex` is empty):

```bat
student-document-system\backend\copy_valex_assets.bat
```

3. Seed clean non-sensitive demo records (optional reset):

```bat
cd student-document-system\backend
venv\Scripts\python.exe manage.py seed_demo_data --reset
```

4. Open the Valex Web Office: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)  
   Swagger API Docs: [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/)

5. Run Flutter in Chrome:

```powershell
$env:Path = "$env:LOCALAPPDATA\flutter\bin;$env:Path"
cd student-document-system\mobile
flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5173
```

## Demo Accounts (Safe Demo-Only Credentials)

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `AdminPass123` |
| Records Personnel 1 | `records_clerk1` | `StaffPass123` |
| Records Personnel 2 | `records_clerk2` | `StaffPass123` |
| Student 1 | `student_demo1` | `StudentPass123` |
| Student 2 | `student_demo2` | `StudentPass123` |
| Student 3 | `student_demo3` | `StudentPass123` |

## Documentation Index

| Deliverable | File |
| --- | --- |
| Scope, Problem Statement, and Measurable Objectives | [docs/problem-scope-objectives.md](docs/problem-scope-objectives.md) |
| Software Requirements Specification | [docs/srs.md](docs/srs.md) |
| Use-Case Diagram & Essential Use-Case Descriptions | [docs/use-cases.md](docs/use-cases.md) |
| Interface Wireframes | [docs/wireframes.md](docs/wireframes.md) |
| API Endpoint Documentation | [docs/api.md](docs/api.md) |
| System Architecture Diagram | [docs/architecture.md](docs/architecture.md) |
| ERD & Data Dictionary | [docs/erd-and-data-dictionary.md](docs/erd-and-data-dictionary.md) |
| Representative Sample Records & E2E Demo Guide | [docs/sample-records-and-demo-guide.md](docs/sample-records-and-demo-guide.md) |
| End-to-End Testing Results | [docs/test-results.md](docs/test-results.md) |
| Installation & APK Guide | [docs/installation-and-apk.md](docs/installation-and-apk.md) |
| User Manual | [docs/user-manual.md](docs/user-manual.md) |
| Capstone Manuscript Draft | [docs/manuscript.md](docs/manuscript.md) |
