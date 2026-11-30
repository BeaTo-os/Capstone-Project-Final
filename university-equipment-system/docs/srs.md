# Software Requirements Specification (summary)

## 1. Users
| Role | Primary channel | Capabilities |
|---|---|---|
| Administrator | Web (+ mobile) | Everything: users, categories, locations, equipment, approvals, issuance, returns, reports, audit logs, settings |
| Custodian | Web + mobile | Equipment, approvals, issuance, returns, overdue and reminders, restricted to assigned locations |
| Borrower | Mobile | Browse, reserve, cancel, view own borrowings and notifications, scan QR |

## 2. Functional requirements
| ID | Requirement |
|---|---|
| FR-01 | Token authentication for the API; session login for the web; deactivated users cannot sign in |
| FR-02 | Administrators manage users (create, edit, activate/deactivate) and custodian location assignments |
| FR-03 | Equipment CRUD with unique asset code, optional unique serial, category, location, quantity, condition, status, photo; deactivation instead of deletion |
| FR-04 | QR code generated on registration (opaque identifier), downloadable, printable, regenerable; lookup endpoint |
| FR-05 | Search, filter, sort and paginate equipment, reservations and borrowings |
| FR-06 | Reservation with start/end, quantity and purpose; start must be in the future and before end |
| FR-07 | Availability check and enforced double-booking prevention at create and approve time |
| FR-08 | Approve (optional remarks, optional mark ready) or reject (reason mandatory); approver cannot approve own request |
| FR-09 | Borrowers can cancel their own pending/approved reservations; staff can cancel with a reason |
| FR-10 | Issuance only for ready reservations: release condition, accessories, expected return; equipment/reservation status updated |
| FR-11 | Return: actual time, return condition, missing accessories, damage notes/photo; damaged equipment moves to maintenance; duplicate returns rejected |
| FR-12 | Overdue detection with overdue-days display, reminders and overdue notices |
| FR-13 | Persisted notifications for nine event types with unread count and mark-read |
| FR-14 | Dashboard KPIs, reports (inventory, reservations, borrowings, returns, overdue, utilization, frequent items, borrower activity) with CSV |
| FR-15 | Audit log of key actions (read-only); singleton system settings |
| FR-16 | OpenAPI/Swagger documentation |

## 3. Non-functional requirements
- **Security**: hashed passwords, token auth, server-side role and object-level checks, no secrets in source, CSRF on web forms, input validation.
- **Integrity**: PostgreSQL constraints, row locking and transactions for stock-affecting operations.
- **Usability**: responsive Valex UI; Material mobile UI with validation and clear error messages.
- **Maintainability**: service layer per app, automated tests, documented API.
- **Portability**: configuration through `.env`; API base URL configurable in the app.
