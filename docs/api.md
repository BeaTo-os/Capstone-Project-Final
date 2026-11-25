# REST API Reference

Interactive docs: `/api/docs/` (Swagger UI), `/api/redoc/`, raw schema `/api/schema/` (validates with 0 errors/warnings via `manage.py spectacular --validate`).

- Base URL: `http://<host>:8000/api/`
- Auth: `Authorization: Token <key>` (obtain via `POST /api/auth/login/`)
- Lists are paginated: `{count, next, previous, results}`; the notifications list adds `unread_count`
- Errors: `{"error": "...", "status_code": 400, "message": "...", "details": {...}}`
- Results are scoped by role: borrowers see only their own reservations, borrowings and notifications; custodians only their assigned locations; administrators everything.

## Authentication and users
| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/auth/login/` | public | `{username, password}` returns token + user |
| POST | `/auth/logout/` | any | Deletes the token |
| GET/PATCH | `/auth/profile/` | any | Own profile |
| POST | `/auth/change-password/` | any | Change password |
| GET | `/users/`, `/users/{id}/` | admin/custodian | List / detail (filters: `role`, `is_active`, `department`, `search`) |
| POST/PUT/PATCH | `/users/`, `/users/{id}/` | admin | Create / update |
| POST | `/users/{id}/toggle-active/` | admin | Activate / deactivate |

## Inventory
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET/POST/PUT/PATCH | `/categories/`, `/locations/` | read: any; write: admin | Reference data |
| GET/POST | `/equipment/` | read: any; create: admin/custodian (own locations) | Filter: `status`, `condition`, `category`, `location`, `search`, `ordering` |
| GET/PUT/PATCH | `/equipment/{id}/` | write: admin/custodian | Detail / edit |
| GET | `/equipment/{id}/availability/?start=&end=&quantity=` | any | ISO-8601 datetimes |
| POST | `/equipment/{id}/regenerate-qr/` | admin/custodian | New QR |
| GET | `/equipment/qr-lookup/?code=` | any | Resolve scanned QR content |

## Reservations
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET/POST | `/reservations/` | any | List (scoped) / create `{equipment, requested_start, requested_end, purpose, quantity}` |
| GET | `/reservations/{id}/` | scoped | Detail |
| POST | `/reservations/{id}/approve/` | admin/custodian | `{remarks, mark_ready}` |
| POST | `/reservations/{id}/reject/` | admin/custodian | `{remarks}` required |
| POST | `/reservations/{id}/mark-ready/` | admin/custodian | Ready for issuance |
| POST | `/reservations/{id}/cancel/` | owner / staff | `{reason}` |

## Borrowing
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/borrowings/` | scoped | Filter `status`, `overdue_only` |
| POST | `/borrowings/issue/` | admin/custodian | `{reservation_id, expected_return_at, condition_before_release, accessories_included, release_remarks}` |
| POST | `/borrowings/{id}/return/` | admin/custodian | multipart or JSON: `condition_on_return`, `missing_accessories`, `damage_reported`, `damage_notes`, `return_remarks`, `return_photo` |
| GET | `/borrowings/overdue/` | scoped | Overdue only |
| POST | `/borrowings/{id}/remind/` | admin/custodian | Send return reminder |

## Notifications, reports, settings
| Method | Path | Access | Purpose |
|---|---|---|---|
| GET | `/notifications/` | own | Includes `unread_count` |
| POST | `/notifications/{id}/mark-read/`, `/notifications/mark-all-read/` | own | |
| GET | `/reports/dashboard/` | admin/custodian | KPI counts |
| GET | `/reports/summary/` | admin/custodian | Report data (filters: `date_from`, `date_to`, `category`, `location`, `equipment`, `borrower`, `custodian`, `status`) |
| GET | `/audit-logs/` | admin/custodian (scoped) | Read-only |
| GET/PUT | `/settings/` | read: admin/custodian; write: admin | System settings |

## Example
```
POST /api/auth/login/            {"username":"borrower1","password":"Borrower@123"}
POST /api/reservations/          {"equipment":20,"requested_start":"2027-01-10T08:00:00Z",
                                  "requested_end":"2027-01-10T12:00:00Z","purpose":"Lab","quantity":1}
```
