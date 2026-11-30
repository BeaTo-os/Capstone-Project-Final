# End-to-End Testing Results

**Project:** Project 5 — Student Document Request, Processing, and Release Management System  
**Last Verified:** 30 November 2026  
**Database Target:** PostgreSQL 16 (`student_document_db` on `127.0.0.1:5433`, plus isolated ephemeral test DB for Django test runs)

---

## 1. Automated Backend Suite (`manage.py check` & `manage.py test`)

**Command executed:**

```powershell
cd "c:\MOBILE APPDEV\student-document-system\backend"
.\venv\Scripts\python.exe manage.py check
.\venv\Scripts\python.exe manage.py test
```

**Verified result (freshly re-run in this session):**
- `manage.py check`: `System check identified no issues (0 silenced).` (`exit_code: 0`)
- `manage.py test`: **`Ran 57 tests in 83.756s` — `OK`** (`57/57` passed, `exit_code: 0`, isolated temporary `MEDIA_ROOT` per test; note `drf-spectacular` emits a non-fatal schema enum naming warning for `ToStatusEnum`)

### Covered Automated Test Modules & Assertions (`57` tests total)

| Test File | Tests | Covered Behavior (Verified from Test Method Implementations) | Result |
| --- | --- | --- | --- |
| `accounts/tests.py` | 3 | Superuser is created with `role="admin"`; student profile requires `student_number`; new user auto-creates a `Profile` via signal. | **PASS** |
| `accounts/tests_api.py` | 6 | Student registration + token login; bad password rejected; student cannot list `/api/staff/` (`403`); duplicate `student_number` rejected; students see only active `DocumentType` rows; students cannot create document types (`403`). | **PASS** |
| `records/tests.py` | 12 | Workflow transitions (happy path, reject from verification, return-for-correction loop, illegal step skipped blocked, released request immutable); `REQ-YYYY-NNNNN` formatting; student cannot change status; history + `ReleaseRecord` generation; rejection requires reason; staff cannot assign; admin cannot verify/process/release; return-for-correction + student resubmit. | **PASS** |
| `records/tests_api.py` | 10 | Student creates request with unique number; cross-student access returns `404`; student cannot update status (`403`); file upload + staff workflow; rejection requires `notes`; staff cannot assign (`403`); admin views all but cannot verify (`403`); staff cannot upload student attachments (`403`); `/api/staff/` excludes admins and `/assign/` rejects admin IDs (`400`); return-for-correction -> replacement upload -> resubmit. | **PASS** |
| `records/tests_e2e.py` | 4 | Full student-staff-release cycle (`register` -> `PATCH /api/profile/me/` -> catalog -> create request -> upload -> admin assigns -> staff `verify` accept -> `status` ready -> `release` -> post-release upload blocked `400` -> detail/history/notification read); staff rejection notification; logout deletes token (`401`); OpenAPI `/api/schema/` + Swagger UI `/api/docs/` load (`200`). | **PASS** |
| `office/tests.py` | 22 | Valex web office: student logins blocked; role-scoped staff dashboard KPIs; staff opens assigned request detail; unassigned staff blocked (`403`); Document Management stage tabs/actions; admin triage assign; admin monitor-only; admin creates document types; staff blocked from catalog/staff management (`403`); staff verify -> process -> release cycle; admin creates/updates/deactivates staff & students; admin deactivation blocked; document-type safe delete/archive; requirement modals & legacy URL redirects; request filters & no delete; verification enforces complete mandatory checks; `ReleaseRecord.delete()` raises `PermissionDenied`; dashboard stats read live DB counts; **sidebar intentionally omits `/releases/` (`assertNotContains`) while including `/reports/`**, and `AssignForm` excludes `admin`. | **PASS** |

---

## 2. Automated Flutter Static Analysis & Unit Tests

**Commands executed:**

```powershell
$env:Path = "$env:LOCALAPPDATA\flutter\bin;$env:Path"
cd "c:\MOBILE APPDEV\student-document-system\mobile"
flutter analyze
flutter test
```

**Verified result (freshly re-run in this session):**
- `flutter analyze`: **`No issues found!`** (`ran in 42.2s`, `exit_code: 0`)
- `flutter test` (`test/models_test.dart` & `test/widget_test.dart`): **`5/5 tests passed`** (`All tests passed!`, `exit_code: 0`)

### Covered Flutter Assertions (`5` tests total)

| Test File | Covered Behavior | Result |
| --- | --- | --- |
| `test/models_test.dart` (4 tests) | Parses `DocumentRequest` list JSON (`request_number`, `document_type_name`, `canUpload`, `isReadyForRelease`, status label, release banner); fallback when API lacks custom release notes; parses `history` & `attachments` on detail payload; `UserAccount` role helpers (`isStudent`, `isRecordsStaff`, `isAdmin`, `isStaff`). | **PASS** |
| `test/widget_test.dart` (1 test) | `statusLabel()` returns expected workflow labels (`Submitted`, `Under Verification`, `For Processing`, `Ready for Release`, `Released`, `Rejected`, `Returned for Corrections`). *No Flutter widget rendering or integration UI driver tests exist in the suite.* | **PASS** |

---

## 3. Historical Live End-to-End Integration Check (Nov 30, 2026)

Prior to finalizing documentation, an ad-hoc HTTP verification script exercised a running Django server (`127.0.0.1:8015`) connected to the seeded PostgreSQL 16 database (`seed_demo_data --reset`) across Token Auth, Session Auth + CSRF, multipart uploads, Chrome Web CORS headers (`http://127.0.0.1:5173`), and Valex HTML templates:

- **Verified flows:** Swagger UI & OpenAPI (`200`), student login with Chrome CORS header (`200`), catalog fetch (`COE`, `COG`, `TOR`), `REQ-2026-00008` creation + `sample_school_id.png` upload (`201`), `.exe` upload rejection (`400`), cross-student access blocked (`404`), student login rejected on Valex `/login/`, admin triage assignment on Valex, unassigned `records_clerk2` blocked (`403`), `records_clerk1` verify -> process -> mark ready -> release -> `/releases/` & `/reports/`, student notification & detail tracking, and return-for-correction upload + resubmit on `REQ-2026-00004`.
- **Important Codebase Notes:**
  1. That ad-hoc script was not committed to the repo. An older untracked helper file `backend/_audit_live.py` remains on disk from an earlier stage before Valex restricted verification/processing/release away from administrators (it posts `accept`/`mark_ready`/`release` as `admin`, which current `office/views.py` blocks with `ValidationError`/`PermissionDenied`).
  2. Live UI clicks inside the Flutter Chrome/Android canvas were not executed by an automated UI driver; Flutter automated coverage consists of `flutter analyze` and the 5 unit tests in `mobile/test/`.
  3. After that live run, `manage.py seed_demo_data --reset` restored the seeded PostgreSQL state (`6` users, `3` document types, `4` requirements, `7` requests `REQ-2026-00001..00007`, `10` attachments, `6` requirement checks, `6` active assignments, `1` release record, `33` history rows, `28` notifications).

---

## 4. Known Testing Scope & Environment Limitation

- **Physical Android APK Build:** `flutter build apk --release` was **not executed** on this workstation because Android Studio / Android SDK is not installed locally, and `mobile/android/app/build.gradle.kts` still carries a `TODO` debug signing configuration for release builds.
