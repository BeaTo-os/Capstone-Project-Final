# System Architecture Diagram

**System:** Student Document Request, Processing, and Release Management System (Project 5)  
**Verified Runtime Stack:** Python 3.14, Django 6.1.3, Django REST Framework 3.18.3, `drf-spectacular` 0.30.0, `django-filter` 26.2, `django-cors-headers` 4.9.0, `psycopg` 3.3.8, Valex Tailwind Templates + ApexCharts, Flutter 3.50.0 (Dart 3.14.0), PostgreSQL 16 (port `5433`)

---

## 1. Component & Communication Architecture

![System Architecture Diagram](diagrams/system_architecture_diagram.png)

*Figure 2. Project 5 Layered System Architecture.*

---

## 2. How Components Communicate

1. **Flutter Mobile App -> Django REST Framework (`/api/*`):**
   - Communicates via HTTP JSON (`application/json`) and multipart file upload (`multipart/form-data`) using `package:http` (`mobile/lib/services/api_client.dart`).
   - Persists the 40-character DRF Token (`Authorization: Token <key>`) and serialized user snapshot locally via `shared_preferences` (`AuthController`), not `flutter_secure_storage` or JWT. Any HTTP `401 Unauthorized` clears cached credentials and redirects to `LoginScreen`.
   - Resolves `ApiConfig.baseUrl` dynamically: `http://127.0.0.1:8000/api` when `kIsWeb` (Chrome Web lab target with `django-cors-headers` allowing `127.0.0.1:5173` and `localhost:5173`), or `http://10.0.2.2:8000/api` for Android emulator unless overridden via `--dart-define=API_BASE=...`. `AndroidManifest.xml` enables `INTERNET` and `usesCleartextTraffic="true"` for local HTTP endpoints.
   - `OpenLink` (`mobile/lib/services/open_link_web.dart` / `open_link_stub.dart`) opens attachment URLs in a browser tab on web and acts as a safe no-op on non-web platforms.
2. **Valex Web Office -> Django Views (`office/`):**
   - Renders server-side HTML templates built on copied course Valex assets (`backend/static/valex/`, `backend/static/office/office.css`, Tailwind utility CSS, ApexCharts) using Django `SessionAuthentication` and CSRF protection.
   - `OfficeLoginView` blocks `student` accounts (`"Students should use the mobile application."`).
   - `StaffRequiredMixin` and `AdminRequiredMixin` enforce role gates; `scope_requests_for_user` restricts `staff` list queues to `assigned_to = request.user` while `staff_can_handle` protects detail actions (`403 Forbidden` for unassigned clerks).
   - List endpoints in DRF paginate at `20` items (`PAGE_SIZE = 20`), whereas Valex ListViews paginate at `15` items (`paginate_by = 15`).
3. **Shared Domain, Workflow & Exception Layer (`accounts`, `catalog`, `records`, `notifications`):**
   - Both `records/views.py` (DRF) and `office/views.py` (Valex) call shared domain methods on `DocumentRequest` (`create_for_student`, `assign_to`, `transition`, `set_requirement_check`, `return_for_correction`, `resubmit_corrections`, `record_release`, `add_remark`).
   - `config/exceptions.py` maps Django `ValidationError` and `PermissionDenied` exceptions from model methods into structured DRF `400 Bad Request` and `403 Forbidden` responses.
   - **Verified Workflow Enforcement Difference:** Valex `RequestDetailView` explicitly requires clicking `Start verification` (`submitted -> under_verification`) and completing all mandatory `RequestRequirementCheck` items before approving to `for_processing`, requires release instructions for `ready_for_release`, and restricts `reject` to verification. Conversely, API `POST /api/requests/{id}/verify/` auto-transitions `submitted -> under_verification -> for_processing|rejected` without `RequestRequirementCheck`, and `/status/` allows rejecting directly from `submitted` or `for_processing` (with optional `notes` on `ready_for_release`).
4. **Database Server (`PostgreSQL 16`):**
   - All 12 project relational tables reside in `student_document_db` on `127.0.0.1:5433` via `psycopg` (`PORT` defaults to `5432` in `settings.py` if `.env` omits `DB_PORT`).
5. **Local Media File Storage (`backend/media/`):**
   - Supporting attachments (`pdf`, `jpg`, `jpeg`, `png`, max 5 MB default) pass `validate_uploaded_file()` (`records/validators.py`), save under `backend/media/attachments/<request_number>/<filename>`, and are served via Django `MEDIA_URL` (`/media/`) when `DEBUG=True`.
6. **Synchronous In-App Notifications (`notifications/`):**
   - Synchronous helper calls in `notifications/services.py` persist `Notification` rows in PostgreSQL on request submission, assignment, return for corrections, student resubmission, and status updates. `settings.py` contains a `MAILERS` console config key that is unused; no outbound email, SMS, or push notifications are sent.

---

## 3. Django Application Modules

| Module | Primary Files | Responsibilities |
| --- | --- | --- |
| `config` | `settings.py`, `urls.py`, `exceptions.py`, `wsgi.py`, `asgi.py` | `.env` configuration, PostgreSQL settings, DRF/Spectacular OpenAPI setup, CORS whitelist, root routes (`/`, `/api/`, `/admin/`, `/media/`), DRF exception handler. |
| `accounts` | `models.py`, `signals.py`, `permissions.py`, `serializers.py`, `views.py`, `urls.py` | Custom `User` (`student`, `staff`, `admin`), auto-provisioned `Profile`, DRF Token register/login/logout/me/profile endpoints, role & object permission classes. |
| `catalog` | `models.py`, `serializers.py`, `views.py`, `urls.py`, `seed_catalog.py` | `DocumentType` (`COE`, `COG`, `TOR`) and `DocumentRequirement` models, catalog CRUD/viewsets, idempotent seeding command. |
| `records` | `models.py`, `workflow.py`, `validators.py`, `filters.py`, `serializers.py`, `views.py`, `seed_demo_data.py` | `DocumentRequest`, `RequestAttachment`, `RequestHistory`, `StaffAssignment`, `RequestRequirementCheck`, immutable `ReleaseRecord`, state machine guard, file validation, request/release/report APIs. |
| `notifications` | `models.py`, `services.py`, `serializers.py`, `views.py`, `urls.py` | `Notification` model, creation helpers (`notify`, `notify_status_change`), `/api/notifications/` endpoints. |
| `office` | `views.py`, `forms.py`, `mixins.py`, `urls.py`, `templatetags/office_extras.py` | Valex session login, role-scoped Dashboard, Document Management stage queues, request action workflow, modal-driven Students/Staff/Catalog views, Release Records, and Reports. |

---

## 4. Server-Enforced Request Status State Machine (`records/workflow.py`)

![Server-Enforced Request Workflow State Machine](diagrams/workflow_state_diagram.png)

*Figure 3. Project 5 Request Status Workflow State Machine (`records/workflow.py`).*

| From Status | Allowed To Status(es) | Trigger / Method | Timestamp & Flag Side Effects |
| --- | --- | --- | --- |
| *(new)* | `submitted` | `DocumentRequest.create_for_student()` | Sets `submitted_at`, generates `REQ-YYYY-NNNNN`, logs initial history, notifies student. |
| `submitted` | `under_verification`, `rejected` | `start_verification`, API `verify()`, `resubmit_corrections()`, or `reject` | `verified_at` stamped if entering `under_verification`; `rejected_at` & `rejection_reason` saved if `rejected`; `awaiting_student_correction` cleared. |
| `under_verification` | `for_processing`, `submitted` *(return for correction)*, `rejected` | `accept`, `return_for_correction()`, or `reject` | `processed_at` stamped on `for_processing`; returning to `submitted` sets `awaiting_student_correction=True` & saves `review_notes`. |
| `for_processing` | `ready_for_release`, `rejected` | `mark_ready` or `reject` (API/Flutter) | `ready_at` stamped and `review_notes` stores release instructions; `rejected_at` on reject. |
| `ready_for_release` | `released` | `DocumentRequest.record_release()` | `released_at` stamped; immutable `ReleaseRecord` created (`1:1`). |
| `released` / `rejected` | *(none — terminal)* | Blocked by `validate_transition()` | Any further transition raises `ValidationError` (`HTTP 400`). |
