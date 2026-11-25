# Test Results

Environment: Windows 11, Python 3.14, Django 6.1.3, PostgreSQL 16 (port 5433), Flutter 3.50.0 / Dart 3.14.0.
Run date: 2026-11-25.

| Suite | Command | Result |
|---|---|---|
| Django check | `manage.py check` | No issues |
| OpenAPI schema | `manage.py spectacular --validate` | 0 errors, 0 warnings |
| Backend unit/API/web tests (PostgreSQL test DB) | `manage.py test` | **21 tests, OK** (~89 s) |
| Live API end-to-end (running server + seeded PostgreSQL) | `python e2e_live_test.py` | **32 / 32 checks passed** |
| Live web page smoke test, per role | `python smoke_web_pages.py` | **0 failures** (admin: 26 pages; custodian: 16; borrower: portal/profile/notifications OK, staff pages blocked with 403/302) |
| Static assets (login page) | HTTP GET of every referenced `/static/` file | All 200 |
| Flutter static analysis | `flutter analyze` | No issues found |
| Flutter unit + widget tests | `flutter test` | **18 tests, all passed** |

## What the backend tests cover (21)
Authentication and role permissions; custodian location scoping; equipment CRUD, QR generation and lookup; availability
and overlap/containment/quantity double-booking prevention; reservation approve/reject/cancel transitions and no self-approval;
issuance and return services (condition, damage -> maintenance, double return); overdue sync; notifications; reports/CSV; web
pages and role redirects.

## Live E2E flow verified (`e2e_live_test.py`)
login (valid/invalid, three roles) -> unauthenticated rejection -> catalog -> availability -> create reservation ->
validation failures (quantity, end before start) -> **double-booking rejection** (full stock reserved and approved, second
borrower's overlapping request rejected) -> borrower cannot approve (RBAC) -> admin approve (ready for issuance) -> issue ->
return -> duplicate return rejected -> notifications and mark-all-read -> dashboard KPIs -> audit-log access control ->
OpenAPI schema -> logout invalidates the token.

## Flutter tests (18)
- Unit: form validators, model parsing, `ApiClient` (token header, error messages, 401 handling, network failure, search/filter parameters, availability request).
- Widget (against an in-memory fake HTTP backend): login validation, failed login message, borrower navigation + dashboard, custodian navigation + KPIs, reservation form validation and submission, expired-session redirect to login.

## Not verified (honest limitations)
- No APK was built or installed (Android SDK missing on this PC).
- The Flutter UI was not run against the live Django server by an automated driver; the live API flow above uses the same endpoints and payloads the app uses.
- Camera QR scanning (`mobile_scanner`) has not been tried on a physical device.
- No automated browser/visual regression test of the Valex pages; only HTTP 200/403 smoke checks and server-side template tests.
- No true multi-process concurrency stress test; double-booking protection is covered by sequential overlap tests plus row-locking in code.
