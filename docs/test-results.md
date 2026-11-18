# Test results

Date of last full automated run: 19 November 2026.

## Backend (`python manage.py test`)

**33 tests, all passed.**

Covered areas:

- User/profile rules (superuser is admin; student number required)
- Student register/login token; bad password; duplicate student number
- Catalog: students see only active types; students cannot create types
- Unique request number `REQ-YYYY-NNNNN`
- Students cannot view another student’s request (404)
- Students cannot change status (403)
- File upload, verify accept, illegal skip to Released (400), process, assign, release, history, notifications, reports
- Rejection requires notes
- Token end-to-end (register → catalog → request → upload → staff process → release → student history)
- Logout invalidates the token
- OpenAPI schema and Swagger UI load
- Valex: students blocked; staff dashboard; office verify/process/release; admin creates document type and staff account

Command:

```bat
student-document-system\backend\run_tests.bat
```

## Flutter

- `flutter analyze` — no issues (after SemanticsBinding import)
- `flutter test` — status labels and JSON parsing of Django payloads

## Live smoke (local server)

| Check | Result |
| --- | --- |
| Swagger `/api/docs/` | HTTP 200 |
| Office login page | HTTP 200 |
| Admin token login | HTTP 200 |
| Catalog (3 seeded types) | HTTP 200 |
| Reports summary | HTTP 200 |
| Bad password | HTTP 400 |
| Valex dashboard after login | Pending queue visible |
| Chrome Flutter catalog | Live COE / COG / TOR cards |
| Chrome Flutter staff queue / profile / alerts | Loaded against API |
| Chrome CORS login from origin `:5173` | HTTP 200 token |

## Remaining test gap

Release APK on a physical Android device is **not yet executed** because the Android SDK is not installed on this machine. Chrome was used as the interactive client for UI checks.
