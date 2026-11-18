# Student Document Request, Processing, and Release Management System

Capstone **Project 5**. Students request academic documents in Flutter. Records personnel verify, process, assign, and release those requests in the Valex Django office and in the Flutter staff screens. Everything is stored in PostgreSQL and exposed through Django REST Framework Token Authentication.

This system **does not generate official TOR/COE files**. It only manages the request, attachments, workflow, and release record.

## Stack

| Layer | Technology |
| --- | --- |
| Backend | Django 6, DRF, Token Auth, PostgreSQL 16 (port 5433) |
| Web office | Django templates + **Valex** (Tailwind) |
| Mobile | Flutter 3.50 (Android + Chrome for lab testing) |
| API docs | Swagger at `/api/docs/` |
| Tests | Django `manage.py test`, `flutter analyze` / `flutter test` |

## Roles

- **Student** — register, profile, catalog, submit request, upload files, track status, read notifications
- **Records personnel** — verify, accept/reject, assign, process, record release
- **Administrator** — all staff actions plus catalog and staff-account management

## Workflow

`Submitted → Under Verification → For Processing → Ready for Release → Released`

A request may also be **Rejected** during verification or processing. Other jumps are blocked on the server.

## Quick start (Windows)

1. Start PostgreSQL 16 and Django (Command Prompt, not a blocked PowerShell script):

```bat
student-document-system\backend\start_backend.bat
```

2. Copy Valex assets once (if `backend\static\valex` is empty):

```bat
student-document-system\backend\copy_valex_assets.bat
```

3. Open the office: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)  
   Swagger: [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/)

4. Run Flutter in Chrome (no Android Studio required for this path):

```powershell
$env:Path = "$env:LOCALAPPDATA\flutter\bin;$env:Path"
cd student-document-system\mobile
flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5173
```

Local demo accounts (development machine):

- Admin office / staff app: `admin` / `AdminPass123`
- Sample student: register in the app, or use `chrome_bea` / `StrongPass123` if that account was created during Chrome testing

## Documentation

| Document | File |
| --- | --- |
| Problem, scope, objectives | [docs/problem-scope-objectives.md](docs/problem-scope-objectives.md) |
| Software Requirements Specification | [docs/srs.md](docs/srs.md) |
| Use cases | [docs/use-cases.md](docs/use-cases.md) |
| Architecture | [docs/architecture.md](docs/architecture.md) |
| ERD and data dictionary | [docs/erd-and-data-dictionary.md](docs/erd-and-data-dictionary.md) |
| API reference | [docs/api.md](docs/api.md) |
| User manual | [docs/user-manual.md](docs/user-manual.md) |
| Installation, Android APK, demo | [docs/installation-and-apk.md](docs/installation-and-apk.md) |
| Test results | [docs/test-results.md](docs/test-results.md) |
| Capstone manuscript draft | [docs/manuscript.md](docs/manuscript.md) |
| Screen outline / wireframes | [docs/wireframes.md](docs/wireframes.md) |

## Repository layout

```
student-document-system/
  backend/     Django project (config, accounts, catalog, records, notifications, office)
  mobile/      Flutter application
  docs/        Capstone documentation
```
