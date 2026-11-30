# Software Requirements Specification (SRS)

**System:** Student Document Request, Processing, and Release Management System (Project 5)  
**Scope:** Documents verified functional, security, and non-functional requirements, RBAC permissions, client inventory, and implementation differences across the Django Web Office (Valex), DRF API, Flutter Mobile Application, and PostgreSQL 16 database.

---

## 1. Purpose

Specify the functional and non-functional requirements implemented in **Project 5**, cross-checked against `backend/accounts`, `backend/catalog`, `backend/records`, `backend/notifications`, `backend/office`, and `mobile/lib/`.

## 2. User Roles

| Role | Code | Verified Interfaces & Capabilities |
| --- | --- | --- |
| **Student** | `student` | Uses Flutter Mobile App / DRF API only (blocked from Valex `/login/`). Registers, updates profile, browses active catalog & guidelines, creates requests (`REQ-YYYY-NNNNN`), uploads/replaces attachments, resubmits returned requests, tracks statuses & history, and reads notifications. |
| **Records Personnel** | `staff` | Uses Valex Web Office and Flutter Staff Mode. Views assigned requests (`assigned_to = user`), previews attachments, verifies requirement checklists (Valex), approves to processing, returns for corrections or rejects with reason, logs processing notes, marks ready with release instructions, and creates immutable `ReleaseRecord` entries. Views read-only `/students/`, `/releases/`, and `/reports/` in Valex. |
| **Administrator** | `admin` | Uses Valex Web Office (plus Flutter monitoring/assignment). Manages `DocumentType` & `DocumentRequirement` catalog, manages Student & Staff accounts (admin deactivation blocked), views all requests, assigns `Submitted` (and `Under Verification` via API) requests to active `staff` accounts, and monitors Dashboard, `/releases/`, and `/reports/`. Cannot verify, process, or release. |

## 3. Functional Requirements

| ID | Requirement | Verification Status |
| --- | --- | --- |
| **FR-01** | Students self-register via `/api/auth/register/` with unique `username`, password (`>= 8` chars), `first_name`, `last_name`, unique `student_number`, `course`, and `year_level`. | **Implemented** *(API accepts `middle_name`, `RegisterScreen` omits it)* |
| **FR-02** | Users authenticate via DRF Token (`/api/auth/login/`). Staff and Admins authenticate via Valex Session (`/login/`); student Valex login is rejected. | **Implemented** |
| **FR-03** | Authenticated users view/update profile via `/api/auth/me/` and `PATCH /api/profile/me/`. | **Implemented** *(omits `middle_name`; `photo` field unused in UI)* |
| **FR-04** | Active document types (`COE`, `COG`, `TOR`, etc.) and ordered requirements are served via `/api/document-types/` and `/api/document-requirements/`. | **Implemented** *(`DocumentRequirementViewSet` not consumed by Flutter)* |
| **FR-05** | Students create requests (`document_type`, `copies >= 1`, `purpose`) receiving sequential `REQ-YYYY-NNNNN` numbers and `submitted` status. | **Implemented** *(Flutter stepper caps UI selection to `1–5`)* |
| **FR-06** | Students upload supporting files (`pdf`, `jpg`, `jpeg`, `png`, `<= 5 MB` default) while `submitted` or `under_verification`; staff/admin blocked (`403`). | **Implemented** *(replacement uploads append new `RequestAttachment` rows)* |
| **FR-07** | Administrators assign `Submitted` (or `Under Verification` via API/Flutter) requests to active `staff` users; admin accounts excluded from assignment. | **Implemented** *(Valex `triage` limits UI assignment to `submitted`)* |
| **FR-08** | Records Personnel access only assigned requests (`assigned_to = user`), verify mandatory requirements (`RequestRequirementCheck` in Valex), approve to `for_processing`, return for correction (`awaiting_student_correction=True`), or reject with mandatory reason. | **Implemented** *(`RequestRequirementCheck` is Valex-only; API `verify/` bypasses checklist)* |
| **FR-09** | Students upload replacement files on returned requests (`submitted` + `awaiting_student_correction=True`) and call `/api/requests/{id}/resubmit/` back to `under_verification`. | **Implemented** |
| **FR-10** | Server workflow (`records/workflow.py`) enforces `Submitted -> Under Verification -> For Processing -> Ready for Release -> Released`, plus `Rejected` and `Under Verification -> Submitted` (return for corrections). | **Implemented** |
| **FR-11** | All status changes, assignments, processing notes, requirement checks, and resubmissions append chronological `RequestHistory` rows. | **Implemented** |
| **FR-12** | Release completion inserts a non-deletable `ReleaseRecord` (`recipient_name`, `delivery_method`, `released_by`, `notes`, `released_at`). | **Implemented** *(`courier` supported in API & `/releases/` filter; omitted from release forms)* |
| **FR-13** | Synchronous in-app `Notification` records persist on submission, assignment, return for corrections, resubmission, and transitions. | **Implemented** *(Flutter marks single item read; `read-all` API only)* |
| **FR-14** | Students see claiming instructions on `Ready for Release` and `Released` requests in Flutter. | **Implemented** *(recording release overwrites `review_notes` if release `notes` are non-empty)* |
| **FR-15** | Valex Dashboard and `/reports/` (`/api/reports/summary/`) compute live totals, queue counts, monthly releases, and average turnaround hours from PostgreSQL. | **Implemented** *(`DashboardView` scopes KPIs for `staff`, except global `recent_activities`; `/reports/` is global)* |
| **FR-16** | Administrators manage document types/requirements (`/document-types/`) and student/staff accounts (`/students/`, `/staff/`). | **Implemented** *(Valex forms omit `processing_days`, `fee`, `allowed_extensions`, `max_file_size_mb`, `display_order`, and `StaffForm` omits `middle_name`)* |
| **FR-17** | System does **not** auto-generate official documents and contains **no** payment or cashier workflows. | **Enforced by Scope** *(`fee` decimal column unused)* |

## 4. Non-Functional Requirements

| ID | Requirement | Verified Implementation |
| --- | --- | --- |
| **NFR-01** | PostgreSQL 16 (`student_document_db`, local port `5433`) is the project relational database. | Verified via `settings.py` and `psycopg 3.3.8`. |
| **NFR-02** | Valex Tailwind HTML/CSS/JS template + ApexCharts renders the Records Office portal (`backend/static/valex/`). | Verified across all Valex templates (`office/tests.py`). |
| **NFR-03** | REST APIs expose OpenAPI 3.0 schema (`/api/schema/`) and Swagger UI (`/api/docs/`). | Verified via `drf-spectacular 0.30.0` (`records/tests_e2e.py`). |
| **NFR-04** | Password hashing, Django password validators, CSRF protection, and role/object permissions are enforced server-side. | Verified in `accounts/`, `records/`, and `office/`. |
| **NFR-05** | Flutter stores DRF token in `shared_preferences`, enforces `HTTP 401` auto-logout, and consumes live endpoints exclusively. | Verified in `mobile/lib/services/`. *(Note: `open_link_stub.dart` is a non-web no-op; `build.gradle.kts` uses debug signing for release builds.)* |

## 5. Role-Based Access Control (RBAC) Matrix

| Capability / Endpoint | Student | Records Personnel (`staff`) | Administrator (`admin`) |
| --- | --- | --- | --- |
| Flutter Login & Profile (`PATCH /api/profile/me/`) | Allowed | Allowed *(no role gate at login)* | Allowed *(no role gate at login)* |
| Valex Web Office Login (`/login/`) | Blocked *(redirect message)* | Allowed *(Session + CSRF)* | Allowed *(Session + CSRF)* |
| Create Request & Upload Attachments | Allowed *(own requests)* | Blocked (`HTTP 403`) | Blocked (`HTTP 403`) |
| Resubmit Returned Request (`/resubmit/`) | Allowed *(own + awaiting)* | Blocked (`HTTP 403`) | Blocked (`HTTP 403`) |
| View Requests & History | Own requests only (`404` others) | Assigned requests only (`403`/`404` others) | All requests *(office-wide)* |
| Triage Assign Staff (`/assign/` & Valex Assign) | Blocked (`HTTP 403`) | Blocked (`HTTP 403`) | Allowed *(active `staff` only)* |
| Verify, Return, Process & Release | Blocked (`HTTP 403`) | Assigned requests only | Blocked (`HTTP 403` / `ValidationError`) |
| Document Catalog & Account Management | Read-only active catalog (`403` write) | Read-only catalog & Students (`403` write) | Full CRUD *(admin deactivation blocked)* |
| Release Records (`/releases/`) & Reports (`/reports/`) | Blocked (`403` / `302`) | Allowed *(office-wide read-only)* | Allowed *(office-wide read-only)* |

## 6. Client Implementation Inventory

| Layer / Module | Active Files | Unused / Legacy / Notes |
| --- | --- | --- |
| Flutter Screens (`mobile/lib/screens/`) | `login_screen.dart`, `register_screen.dart`, `home_shell.dart`, `home_dashboard_screen.dart`, `document_picker_screen.dart`, `new_request_screen.dart`, `attachments_screen.dart`, `request_detail_screen.dart`, `history_screen.dart`, `notifications_screen.dart`, `profile_screen.dart`, `request_list_screen.dart`, `staff_actions_screen.dart` | `catalog_screen.dart`, `document_detail_screen.dart`, and `tracking_screen.dart` are unused legacy screens left in the repo. |
| Flutter Services & Widgets (`mobile/lib/`) | `api_client.dart`, `auth_controller.dart`, `attachment_picker*.dart`, `picked_attachment.dart`, `open_link*.dart`, `app_frame.dart`, `auth_shell.dart`, `document_type_card.dart`, `empty_state.dart`, `greeting_header.dart`, `logout_button.dart`, `notifications_button.dart`, `status_chip.dart` | `open_link_stub.dart` is a no-op on non-web mobile targets (`open_link_web.dart` handles Web). |
| Valex Templates (`backend/templates/office/`) | `base.html`, `login.html`, `dashboard.html`, `document_management.html`, `request_detail.html`, `document_types.html`, `document_type_form.html`, `students.html`, `student_form.html`, `staff.html`, `staff_form.html`, `releases.html`, `release_detail.html`, `reports.html`, `includes/*.html` | `settings.html`, `requests.html`, `student_detail.html`, `staff_detail.html`, `document_type_detail.html`, `requirements.html`, `requirement_detail.html`, and `requirement_form.html` are superseded by modals and view redirects. |

## 7. Verified Implementation Differences, Incomplete Features & Legacy Artifacts

| Item | Actual Verified Behavior in Source Code |
| --- | --- |
| Valex vs. API Verification Gate | Valex `RequestDetailView` requires `Start verification` and `mandatory_requirements_complete()` (`RequestRequirementCheck`) before accepting to `for_processing`. `POST /api/requests/{id}/verify/` has no `RequestRequirementCheck` DRF endpoint and auto-transitions `submitted -> under_verification -> for_processing`. |
| Attachment Replacement Semantics | `POST /api/requests/{id}/attachments/` appends a new `RequestAttachment` row rather than deleting older uploads. Flutter `AttachmentsScreen` renders the newest file (`-uploaded_at`), while detail screens display all uploaded attachments. |
| Sidebar Navigation & `/releases/` | `includes/sidebar.html` intentionally omits `Release Records` (asserted in `office/tests.py`). `/releases/` and `/releases/<pk>/` work via direct URL, while `action="release"` redirects to `/document-management/?stage=released`. |
| Unused / Omitted Model Fields (`fee`, `photo`, `middle_name`, `processing_days`) | `catalog_documenttype.fee` (`0.00`) is out-of-scope billing residue unused in UI. `Profile.photo` has no upload UI. `middle_name` works in `RegisterSerializer` and `StudentForm`, but is missing from `ProfileUpdateSerializer`, `RegisterScreen`, `ProfileScreen`, `models.dart`, and `StaffForm`. `processing_days`, `allowed_extensions`, `max_file_size_mb`, `display_order` are omitted from Valex catalog/requirement modal forms. |
| `courier` Delivery Method | Defined on `ReleaseRecord.DeliveryMethod`, accepted by `POST /api/requests/{id}/release/`, and filterable on `/releases/`, but omitted from Valex `ReleaseForm` and Flutter `StaffActionsScreen` dropdowns. |
| API Endpoints Unused by Flutter `ApiClient` | `POST /api/notifications/read-all/`, `GET /api/reports/summary/`, `GET /api/releases/`, and `/api/document-requirements/` have no caller methods in `mobile/lib/services/api_client.dart`. |
| Rejection, Triage & Dashboard Scope Nuances | API/Flutter allow rejecting during `submitted` or `for_processing` and assigning during `under_verification`; Valex limits triage to `submitted` and UI reject to verification. `DashboardView.recent_activities` is global even for `staff`; `/reports/` and `/releases/` are global for both `staff` and `admin`. |
| Android Build, Signing & Legacy Script | `build.gradle.kts` retains a `TODO` debug signing config for release builds, and Android SDK is absent on this workstation (`flutter build apk` not run). `config/settings.py` `MAILERS` console setting is unused. `backend/_audit_live.py` reflects an older pre-triage-split audit script. |
