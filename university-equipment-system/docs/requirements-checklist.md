# Project 2 Requirements Checklist & Module Mapping

**Source Documents:**
1. `docs/capstone-projects-finals.pdf` — **PROJECT 2: University Equipment Inventory, Reservation, and Borrowing Management System** (pages 3–4, plus Common Requirements, Submission Package, and Evaluation Rubric on pages 8–9)
2. Master Specification & Valex Web Administration Requirements

---

## 1. Alignment & Conflict Analysis (PDF vs. Master Prompt)

1. **Web CSS Framework (`Bootstrap` vs. `Valex Tailwind/Preline`)**
   - *PDF*: "Django templates, HTML, CSS, JavaScript, Bootstrap/tailwind"
   - *Master Prompt*: Section 4 mentions "Bootstrap or compatible styling", while Section 5 requires using the workspace `valex/` template (`valex/HTML/dist/`), which is built with **Tailwind CSS v3.4.1 + Preline UI v2.0.3**.
   - *Resolution*: Use Valex's native Tailwind CSS + Preline assets (`static/valex/css/style.css`, `preline.js`, `defaultmenu.js`, `custom.js`), preserving Valex's authentic visual design while remaining 100% compliant with the PDF's "Bootstrap/tailwind" standard.
2. **Android Release APK Environment**
   - *PDF & Master Prompt*: Require an installable Android release APK (`flutter build apk --release`).
   - *Host Environment Check*: Flutter 3.50.0 / Dart 3.14.0 is installed, **Android Studio / Android SDK is not currently installed** on this Windows machine (`flutter doctor` reports `Unable to locate Android SDK`).
   - *Resolution*: Complete the full Flutter Android project with Gradle, AndroidManifest permissions (`INTERNET`, `CAMERA`), QR scanner integration, tests, and Chrome/web runtime verification against the real Django + PostgreSQL API, and document exact APK build steps once Android SDK is installed (never falsely claiming an APK binary was compiled without the SDK).
3. **Borrower Web Access**
   - *PDF & Master Prompt*: Borrowers primarily use the Flutter mobile app; Administrators and Custodians use the Django Valex web interface.
   - *Resolution*: Enforce strict server-side role permissions on all admin/custodian Django views (`403 Forbidden` if a Borrower accesses management URLs), while providing Borrowers a clean read-only self-service web dashboard (`/my-portal/`) if they sign into web, or seamless mobile access via DRF.

---

## 2. Project 2 Functional & Technical Requirements Checklist

| # | Requirement (PDF + Master Prompt) | Planned Module | Implementation Target |
|---|---|---|---|
| 1 | Three user roles: Administrator, Custodian, Borrower | `accounts` | `User` model (`ADMINISTRATOR`, `CUSTODIAN`, `BORROWER`), `university_id`, `department`, `assigned_locations` |
| 2 | Authentication & DRF token auth + role/object permissions | `accounts` | Django session login (web), DRF `TokenAuthentication`, custom DRF permission classes & queryset scoping |
| 3 | User management (Admin CRUD, activate/deactivate, borrowers/custodians) | `accounts`, `web` | `/api/users/`, `/users/borrowers/`, `/users/custodians/`, create/edit/toggle-active |
| 4 | Equipment registry (asset code, serial, category, brand, model, location, lab/office, qty, condition, status, acquisition info, photo, QR, custodian, timestamps) | `inventory` | `Category`, `Location`, `Equipment` models + unique/check constraints |
| 5 | Separate Condition (`Excellent`, `Good`, `Fair`, `Damaged`, `Under Maintenance`) & Status (`Available`, `Reserved`, `Borrowed`, `Under Maintenance`, `Inactive`) | `inventory` | Distinct enum fields + automatic `sync_equipment_availability_status` |
| 6 | Inventory CRUD, search, filter, sort, pagination, deactivation (no delete if history exists) | `inventory`, `web` | `PROTECT` foreign keys, soft-deactivate action, blocking reservations/issuance when inactive |
| 7 | QR code generation on registration, storage/regeneration, display, download, printable label, QR lookup API | `inventory`, `web` | `qrcode` PNG generation, opaque `qr_identifier`, `/api/equipment/qr-lookup/`, printable label view |
| 8 | Reservation workflow (`Pending`, `Approved`, `Rejected`, `Cancelled`, `Ready for Issuance`, `Issued`, `Completed`) | `reservations` | `Reservation` model with unique `RES-YYYY-NNNNN` ref, validated state machine |
| 9 | Availability checking & strict double-booking prevention (overlap, containment, identical, concurrent, active borrowing, maintenance, quantity) | `reservations` | `check_equipment_availability()` + `@transaction.atomic` + `SELECT ... FOR UPDATE` row locking |
| 10 | Approval/rejection workflow (remarks, mandatory rejection reason, re-check availability, no self-approval) | `reservations`, `web` | `approve_reservation()`, `reject_reservation()`, `mark_ready_for_issuance()` |
| 11 | Issuance/borrowing workflow (`BRW-YYYY-NNNNN`, release condition, accessories, expected return, custodian, update equipment & reservation) | `borrowing`, `web` | `BorrowingTransaction` model + `issue_equipment()` transactional service |
| 12 | Return processing (actual return time, returned condition, missing accessories, damage notes/photo, update equipment & preserve issuance history) | `borrowing`, `web` | `process_return()` transactional service + damaged -> `UNDER_MAINTENANCE` |
| 13 | Overdue monitoring (auto detection, overdue days, reminders, dashboard/list/filter/report) | `borrowing`, `notifications` | `sync_overdue_transactions()`, `check_overdue` command, overdue views & API |
| 14 | Database-persisted in-app notifications (9 event types, unread counts, mark read, web & mobile) | `notifications` | `Notification` model, `/api/notifications/`, web navbar dropdown & inbox |
| 15 | Dashboard KPIs (12 metrics) & reports (inventory, reservations, borrowings, returns, overdue, utilization, frequent items, borrower activity) + CSV export | `reports`, `web` | Aggregation services, ApexCharts visualizations, print-friendly & CSV export views |
| 16 | Immutable audit log & transaction history + system settings | `reports`, `web` | `AuditLog` model (read-only API/admin), `SystemSetting` configuration page |
| 17 | Valex Django web UI (base layout, partials, responsive tables, all 23 admin pages) | `web`, `templates` | Selective assets in `static/valex/`, template inheritance, real DB queries |
| 18 | OpenAPI / Swagger API documentation | `config` | `drf-spectacular` (`/api/schema/`, `/api/docs/`, `/api/redoc/`) |
| 19 | Flutter Android mobile app (Borrower & Custodian workflows, QR scanner, real DRF API, secure storage) | `mobile` | Flutter 3.50 app with `http`, `flutter_secure_storage`, `mobile_scanner`, `image_picker`, `provider` |
| 20 | PostgreSQL database + `.env.example` + automated tests (API, permissions, concurrency, E2E, Flutter) | `backend`, `mobile`, `docs` | PostgreSQL 16 (`university_equipment_db`), unit/API/concurrency/E2E tests, Flutter widget/unit tests |
