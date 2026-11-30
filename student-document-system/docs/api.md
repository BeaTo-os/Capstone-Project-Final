# API reference

Base URL (Chrome / this PC): `http://127.0.0.1:8000/api`  
Base URL (Android emulator): `http://10.0.2.2:8000/api`  
Interactive Swagger: [http://127.0.0.1:8000/api/docs/](http://127.0.0.1:8000/api/docs/)  
OpenAPI schema: `/api/schema/`

Header after login: `Authorization: Token <key>`

List endpoints are paginated (`count`, `next`, `previous`, `results`). Page size is 20.

## Auth and profile

| Method | Path | Who | Body / notes |
| --- | --- | --- | --- |
| POST | `/auth/register/` | public | username, password, password_confirm, names, student_number, course, year_level. Returns `{token, user}` |
| POST | `/auth/login/` | public | username, password. Returns `{token, user}` |
| POST | `/auth/logout/` | auth | Deletes the token |
| GET | `/auth/me/` | auth | Current user + profile |
| GET/PATCH | `/profile/me/` | auth | Update name, email, course, year_level, contact, address |
| GET | `/staff/` | staff/admin | Directory used when assigning |

## Catalog

| Method | Path | Who |
| --- | --- | --- |
| GET | `/document-types/` | any logged-in user; students see active only |
| GET | `/document-types/{id}/` | includes `requirements` |
| POST/PATCH | `/document-types/` | admin only |
| GET | `/document-requirements/` | auth |

## Requests

| Method | Path | Who | Notes |
| --- | --- | --- | --- |
| GET | `/requests/` | owner or staff | `?status=` `?search=` |
| POST | `/requests/` | student | `{document_type, copies, purpose}` |
| GET | `/requests/{id}/` | owner or staff | Detail, history, attachments, release_instructions |
| POST | `/requests/{id}/attachments/` | owner (multipart) | fields `requirement`, `file` |
| GET | `/requests/{id}/history/` | owner or staff | |
| POST | `/requests/{id}/verify/` | staff | `{decision: accept\|reject, notes}` |
| POST | `/requests/{id}/status/` | staff | `{status, notes}` — must be an allowed next status |
| POST | `/requests/{id}/assign/` | staff | `{staff_id, notes}` |
| POST | `/requests/{id}/release/` | staff | `{recipient_name, delivery_method, notes}` |

## Notifications and reports

| Method | Path | Who |
| --- | --- | --- |
| GET | `/notifications/` | current user |
| POST | `/notifications/{id}/read/` | owner |
| POST | `/notifications/read-all/` | owner |
| GET | `/reports/summary/` | staff/admin | `by_status`, `pending_queue`, `released_this_month`, `average_turnaround_hours`, `total_requests` |

## Sample login

```http
POST /api/auth/login/
Content-Type: application/json

{"username": "admin", "password": "AdminPass123"}
```

```json
{"token": "…", "user": {"id": 1, "username": "admin", "role": "admin"}}
```

## Error format

DRF validation returns 400 with field keys, for example `{"purpose": ["This field is required."]}`. Permission failures return 403. Missing objects return 404. Expired/missing tokens return 401.
