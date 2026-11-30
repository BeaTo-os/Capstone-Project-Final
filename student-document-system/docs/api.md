# API Endpoint Documentation

**System:** Student Document Request, Processing, and Release Management System (Project 5)  
**Framework:** Django REST Framework `3.18.3` + `drf-spectacular 0.30.0` + `django-filter 26.2`  
**Base URLs:**
- Local PC / Chrome Web (`kIsWeb`): `http://127.0.0.1:8000/api`
- Android Emulator: `http://10.0.2.2:8000/api` *(configurable at build time via `--dart-define=API_BASE=...`)*
- OpenAPI 3.0 Schema: `GET /api/schema/` (`AllowAny`)
- Interactive Swagger UI: `GET /api/docs/` (`AllowAny`)

---

## 1. Conventions, Authentication & Error Normalization

- **Authentication:** `Authorization: Token <key>` (`authtoken_token`, primary for Flutter Mobile App, stored client-side in `shared_preferences`) or Django `SessionAuthentication`.
- **Default Permission:** `IsAuthenticated` unless noted as `AllowAny`.
- **Pagination:** List endpoints return `{ "count": int, "next": url|null, "previous": url|null, "results": [...] }` (`PAGE_SIZE = 20`), **except** `GET /api/requests/{id}/history/` which returns an unpaginated JSON array `[...]`.
- **Error Formatting (`config/exceptions.py`):** Converts Django `ValidationError` into HTTP `400 Bad Request` (`message_dict` or list) and `PermissionDenied` into HTTP `403 Forbidden` (`{"detail": "..."}`). Standard DRF `401 Unauthorized`, `404 Not Found` (including role-scoped missing records), and `405 Method Not Allowed` apply automatically.

---

## 2. API Endpoint Summary Tables

### Table 1. Authentication, Profile, Staff Directory, and Document Catalog Endpoints

| Method | URL | Role / Permission | Request Body / Params | Success Response | Error Codes |
| --- | --- | --- | --- | --- | --- |
| `POST` | `/api/auth/register/` | `AllowAny` (creates `student` only) | `username`, `password`, `password_confirm`, `first_name`, `last_name`, `student_number`, `course`, `year_level`; opt: `email`, `middle_name`, `contact_number`, `address` | `201 Created` `{token, user}` | `400` |
| `POST` | `/api/auth/login/` | `AllowAny` (`student`, `staff`, `admin`) | `username`, `password` | `200 OK` `{token, user}` | `400` |
| `POST` | `/api/auth/logout/` | `IsAuthenticated` | None | `204 No Content` | `401` |
| `GET` | `/api/auth/me/` | `IsAuthenticated` | None | `200 OK` `UserSerializer` | `401` |
| `GET` | `/api/profile/me/` | `IsAuthenticated` | None | `200 OK` `UserSerializer` | `401` |
| `PATCH` | `/api/profile/me/` | `IsAuthenticated` | Partial `first_name`, `last_name`, `email`, `course`, `year_level`, `contact_number`, `address`, `photo` *(no `middle_name`)* | `200 OK` `UserSerializer` | `400`, `401` |
| `GET` | `/api/staff/` | `IsRecordsStaffOrAdmin` (`staff`, `admin`) | Query: `search`, `page` | `200 OK` paginated active `role="staff"` users | `401`, `403` |
| `GET` | `/api/document-types/` | `IsAuthenticated` (`student` sees active only) | Query: `is_active`, `search`, `ordering`, `page` | `200 OK` paginated `DocumentTypeSerializer` w/ nested `requirements` | `401` |
| `GET` | `/api/document-types/{id}/` | `IsAuthenticated` (`student` active only) | Path: `id` | `200 OK` `DocumentTypeSerializer` | `401`, `404` |
| `POST` | `/api/document-types/` | `IsAdministrator` (`admin` only) | `code`, `name`, `description`, `guidelines`, opt: `processing_days`, `fee`, `is_active` | `201 Created` `DocumentTypeSerializer` | `400`, `401`, `403` |
| `PUT` / `PATCH` | `/api/document-types/{id}/` | `IsAdministrator` | Full/partial `DocumentType` fields | `200 OK` `DocumentTypeSerializer` | `400`, `401`, `403`, `404` |
| `DELETE` | `/api/document-types/{id}/` | `IsAdministrator` | Path: `id` *(soft-archives `is_active=False`)* | `204 No Content` | `401`, `403`, `404` |
| `GET` | `/api/document-requirements/` | `IsAuthenticated` (`student` active types only) | Query: `document_type`, `is_mandatory`, `search`, `page` | `200 OK` paginated `DocumentRequirementSerializer` | `401` |
| `GET` | `/api/document-requirements/{id}/` | `IsAuthenticated` | Path: `id` | `200 OK` `DocumentRequirementSerializer` | `401`, `404` |
| `POST` / `PUT` / `PATCH` / `DELETE` | `/api/document-requirements/` & `/{id}/` | `IsAdministrator` | `document_type`, `name`, `description`, `is_mandatory`, `allowed_extensions`, `max_file_size_mb`, `display_order` | `201` / `200` / `204` | `400`, `401`, `403`, `404` |

### Table 2. Document Request, Workflow, Release Records, Reports, and Notification Endpoints

| Method | URL | Role / Permission | Request Body / Params | Success Response | Error Codes |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/requests/` | `IsAuthenticated` (scoped: own/`assigned_to`/all) | Query: `status`, `document_type`, `assigned_to` (`me`\|id), `search`, `ordering`, `page` | `200 OK` paginated `DocumentRequestListSerializer` | `401` |
| `POST` | `/api/requests/` | `IsStudent` | `document_type`, `copies` (`>=1`), `purpose` | `201 Created` `DocumentRequestDetailSerializer` (`REQ-YYYY-NNNNN`) | `400`, `401`, `403` |
| `GET` | `/api/requests/{id}/` | `IsRequestOwnerOrStaff` (owner / assigned staff / admin) | Path: `id` | `200 OK` `DocumentRequestDetailSerializer` | `401`, `404` |
| `PUT` / `PATCH` / `DELETE` | `/api/requests/{id}/` | Not allowed (`http_method_names = ["get","post","head","options"]`) | — | — | `405` |
| `POST` | `/api/requests/{id}/attachments/` | `IsStudent` + owner (`submitted` \| `under_verification`) | `multipart/form-data`: `file` (req), `requirement` (opt ID) | `201 Created` `RequestAttachmentSerializer` | `400`, `401`, `403`, `404` |
| `GET` | `/api/requests/{id}/history/` | `IsRequestOwnerOrStaff` | Path: `id` | `200 OK` JSON array of `RequestHistorySerializer` | `401`, `404` |
| `POST` | `/api/requests/{id}/assign/` | `IsAdministrator` | `staff_id` (active `staff` PK), opt `notes` | `200 OK` `DocumentRequestDetailSerializer` | `400`, `401`, `403`, `404` |
| `POST` | `/api/requests/{id}/verify/` | `IsRecordsStaff` + assigned | `decision` (`"accept"`\|`"reject"`), `notes` (req on reject) | `200 OK` `DocumentRequestDetailSerializer` | `400`, `401`, `403`, `404` |
| `POST` | `/api/requests/{id}/return-for-correction/` | `IsRecordsStaff` + assigned | `notes` (required) | `200 OK` (`status="submitted"`, `awaiting_student_correction=true`) | `400`, `401`, `403`, `404` |
| `POST` | `/api/requests/{id}/resubmit/` | `IsStudent` + owner | Empty body `{}` | `200 OK` (`status="under_verification"`) | `400`, `401`, `403`, `404` |
| `POST` | `/api/requests/{id}/status/` | `IsRecordsStaff` + assigned | `status` (valid transition), `notes` (req on reject) | `200 OK` `DocumentRequestDetailSerializer` | `400`, `401`, `403`, `404` |
| `POST` | `/api/requests/{id}/release/` | `IsRecordsStaff` + assigned (`ready_for_release`) | `recipient_name`, `delivery_method` (`campus_pickup`\|`authorized_representative`\|`courier`), opt `notes` | `201 Created` `ReleaseRecordSerializer` | `400`, `401`, `403`, `404` |
| `GET` | `/api/releases/` & `/{id}/` | `IsRecordsStaffOrAdmin` | Query: `delivery_method`, `search`, `page` | `200 OK` `ReleaseRecordSerializer` (read-only; writes -> `405`) | `401`, `403`, `404`, `405` |
| `GET` | `/api/reports/summary/` | `IsRecordsStaffOrAdmin` | None | `200 OK` `{by_status, pending_queue, released_this_month, average_turnaround_hours, total_requests}` | `401`, `403` |
| `GET` | `/api/notifications/` & `/{id}/` | `IsAuthenticated` (own notifications only) | Query: `is_read`, `page` | `200 OK` `NotificationSerializer` | `401`, `404` |
| `POST` | `/api/notifications/{id}/read/` | `IsAuthenticated` (owner) | None | `200 OK` `NotificationSerializer` (`is_read: true`) | `401`, `404` |
| `POST` | `/api/notifications/read-all/` | `IsAuthenticated` | None | `200 OK` `{"updated": int}` | `401` |
| `GET` | `/api/schema/` & `/api/docs/` | `AllowAny` | Query: `format` on schema | `200 OK` OpenAPI 3.0 YAML/JSON & Swagger HTML | — |

---

## 3. Detailed Request & Response Specifications

### 3.1 Authentication & Profile (`accounts/urls.py`)

#### `POST /api/auth/register/`
- **Request Body (`application/json`):**
  ```json
  {
    "username": "student_new",
    "password": "StrongPassword123",
    "password_confirm": "StrongPassword123",
    "email": "student.new@student.demo.local",
    "first_name": "Mateo",
    "last_name": "Reyes",
    "middle_name": "Cruz",
    "student_number": "2026-00999",
    "course": "BS Information Technology",
    "year_level": "1st_year",
    "contact_number": "09170000999",
    "address": "10 Sample Ave., Demo City"
  }
  ```
  *(Valid `year_level`: `1st_year`, `2nd_year`, `3rd_year`, `4th_year`, `5th_year`, `graduate`. Optional: `email`, `middle_name`, `contact_number`, `address`. Flutter `RegisterScreen` currently omits `middle_name`.)*
- **Response (`201 Created`):**
  ```json
  {
    "token": "9f8e7d6c5b4a3210...",
    "user": {
      "id": 7,
      "username": "student_new",
      "email": "student.new@student.demo.local",
      "first_name": "Mateo",
      "last_name": "Reyes",
      "role": "student",
      "profile": {
        "student_number": "2026-00999",
        "employee_id": null,
        "middle_name": "Cruz",
        "course": "BS Information Technology",
        "year_level": "1st_year",
        "contact_number": "09170000999",
        "address": "10 Sample Ave., Demo City",
        "photo": null
      }
    }
  }
  ```

#### `GET /api/profile/me/` and `PATCH /api/profile/me/`
- Editable fields in `ProfileUpdateSerializer`: `first_name`, `last_name`, `email`, `course`, `year_level`, `contact_number`, `address`, `photo`. *(Note: `middle_name` is returned read-only in `ProfileSerializer` and omitted from `ProfileUpdateSerializer`; `photo` is exposed in the API serializer but has no upload control in Flutter or Valex.)*

---

### 3.2 Document Catalog (`catalog/urls.py`)

#### `GET /api/document-types/` and `GET /api/document-types/{id}/`
- Students receive `is_active = True` records only; `staff` and `admin` see all records.
- Example detail payload (`200 OK`):
  ```json
  {
    "id": 3,
    "code": "tor",
    "name": "Transcript of Records",
    "description": "Official transcript of academic records.",
    "guidelines": "A transcript usually takes longer to process...",
    "processing_days": 7,
    "fee": "0.00",
    "is_active": true,
    "requirements": [
      {
        "id": 3,
        "document_type": 3,
        "name": "Valid government or school ID",
        "description": "Readable photo or PDF of a valid ID.",
        "is_mandatory": true,
        "allowed_extensions": "pdf,jpg,jpeg,png",
        "max_file_size_mb": 5,
        "display_order": 1
      }
    ],
    "created_at": "2026-11-30T00:00:00+08:00",
    "updated_at": "2026-11-30T00:00:00+08:00"
  }
  ```
- **API vs. Valex Note:** `DELETE /api/document-types/{id}/` always performs a soft archive (`is_active = False`), whereas Valex `DocumentTypeDeleteView` deletes unlinked types and archives linked ones. `fee` (`0.00`) is unused in all UIs.

---

### 3.3 Document Requests & Workflow Actions (`records/urls.py`)

- **List vs. Detail Serializer Difference:** `GET /api/requests/` returns `DocumentRequestListSerializer` (`id`, `request_number`, `student`, `student_name`, `student_username`, `document_type`, `document_type_name`, `copies`, `purpose`, `status`, `assigned_to`, `assigned_to_name`, `awaiting_student_correction`, `submitted_at`, `updated_at`), omitting `review_notes`, `correction_remarks`, `rejection_reason`, `attachments`, `history`, `assignments`, `release_record`, and `release_instructions` (which appear on `GET /api/requests/{id}/` and action responses).
- **HTTP Methods Guard:** `PUT`, `PATCH`, and `DELETE` on `/api/requests/` and `/api/requests/{id}/` return `405 Method Not Allowed`.
- **Verification Checklist API Gap:** `RequestRequirementCheck` (per-requirement complete/incomplete records used in Valex `RequestDetailView`) has **no DRF endpoint**. Consequently, `POST /api/requests/{id}/verify/` (`decision: "accept"`) transitions `submitted -> under_verification -> for_processing` without enforcing `mandatory_requirements_complete()`, whereas Valex requires explicit `Start verification` plus all mandatory `RequestRequirementCheck` items marked complete before advancing to `For Processing`.
- **Upload Append Behavior:** `POST /api/requests/{id}/attachments/` validates extension and byte limit (`records/validators.py`), writes under `media/attachments/<request_number>/`, and appends a new `RequestAttachment` row (even when replacing a requirement file).
- **Status & Rejection Flexibility:** `POST /api/requests/{id}/status/` enforces `records/workflow.py` (`ALLOWED_TRANSITIONS`), allowing `staff` to reject from `submitted`, `under_verification`, or `for_processing` with non-empty `notes` (whereas Valex UI exposes rejection only during verification). `Notes` for `ready_for_release` are optional in `StatusUpdateSerializer` (Flutter supplies `"Document ready for release."` when empty; Valex `ReleaseReadyForm` requires non-empty release instructions).
- **Release Recording (`POST /api/requests/{id}/release/`):** Accepts `campus_pickup`, `authorized_representative`, or `courier` (Valex `ReleaseForm` and Flutter `StaffActionsScreen` expose only the first two in UI dropdowns).

---

### 3.4 Releases, Reports, Notifications & Flutter Client Coverage

- `ReportSummaryView` (`GET /api/reports/summary/`) returns global metrics across all `DocumentRequest` rows (accessible to both `staff` and `admin`):
  ```json
  {
    "by_status": {"submitted": 2, "under_verification": 1, "for_processing": 1, "ready_for_release": 1, "released": 1, "rejected": 1},
    "pending_queue": 5,
    "released_this_month": 1,
    "average_turnaround_hours": 28.0,
    "total_requests": 7
  }
  ```
- **Flutter `ApiClient` Endpoint Coverage Note:** `mobile/lib/services/api_client.dart` implements auth, profile, staff directory, document types, requests, attachments, history, assign, verify, return-for-correction, resubmit, status update, release, notifications list, and single-item notification read (`POST /api/notifications/{id}/read/`). It does **not** currently invoke `POST /api/notifications/read-all/`, `GET /api/reports/summary/`, `GET /api/releases/`, or `/api/document-requirements/`.

---

## 4. Valex Web Records Office Routes (`office/urls.py`, Session Auth)

| Route | Method(s) | Access Control | Implemented Behavior & Verification Notes |
| --- | --- | --- | --- |
| `/login/`, `/logout/` | `GET` / `POST` | Public / Staff + Admin | `OfficeLoginView` rejects `student` accounts (`"Students should use the mobile application."`). |
| `/` | `GET` | `StaffRequiredMixin` | Role-scoped KPIs, ApexCharts status breakdown, document-type bars, recent request filter table; `recent_activities` renders global `RequestHistory`. |
| `/document-management/` | `GET` | `StaffRequiredMixin` | Stage tabs: Admin (`all`, `triage`, `released`); Staff (`all`, `verification`, `processing`, `ready`, `released`). Inline `show_search_filters` and `show_sort_filter` are disabled in `DocumentManagementView`; navbar search filters by `q`. |
| `/requests/<pk>/` | `GET` / `POST` | `StaffRequiredMixin` + `staff_can_handle` | Admin sees triage assignment (`submitted` only in Valex `triage`); assigned `staff` sees requirement checks, modal preview, start verification, accept/return/reject, processing remark/mark ready, and confirm release (release redirects to `/document-management/?stage=released`). |
| `/releases/`, `/releases/<pk>/` | `GET` | `StaffRequiredMixin` | Searchable release log (includes `courier` filter option) and printable detail view showing non-deletable status. **Not linked in `sidebar.html`** (reachable via direct URL). |
| `/reports/` | `GET` | `StaffRequiredMixin` | Global turnaround hours, totals, and ApexCharts document-type donut chart. |
| `/students/`, `/students/<pk>/` | `GET` | `StaffRequiredMixin` | Search (`q`) + `course` + `year_level` filters; table hides `student_number`; `StudentDetailView.get` redirects to `/students/` where JS view/edit modals render. |
| `/students/new/`, `/students/<pk>/edit/`, `/students/<pk>/status/` | `GET` / `POST` | `AdminRequiredMixin` | Admin creates student (`STU-NNNNN` auto-allocated), edits profile, or toggles `is_active`. |
| `/staff/`, `/staff/<pk>/` | `GET` | `AdminRequiredMixin` | Search (`q`) + `role` filter (`staff` / `admin`); `StaffDetailView.get` redirects to `/staff/` where JS view/edit modals render. |
| `/staff/new/`, `/staff/<pk>/edit/`, `/staff/<pk>/status/` | `GET` / `POST` | `AdminRequiredMixin` | Staff/Admin creation (`employee_id` required), edit, and active status toggle (`admin` deactivation blocked). `StaffForm` omits `middle_name`. |
| `/document-types/`, `/document-types/<pk>/` | `GET` | `AdminRequiredMixin` | Lists types with inline requirements; `DocumentTypeDetailView.get` redirects to `/document-types/` where JS view/edit/requirement modals render. `DocumentTypeForm` omits `processing_days` and `fee`. |
| `/document-types/new/`, `/<pk>/edit/`, `/<pk>/archive/`, `/<pk>/delete/` | `GET` / `POST` | `AdminRequiredMixin` | Catalog CRUD (`delete` archives linked types, hard-deletes unlinked types). |
| `/document-types/<pk>/requirements/add/`, `/requirements/new/`, `/requirements/<pk>/edit/`, `/requirements/<pk>/delete/` | `GET` / `POST` | `AdminRequiredMixin` | Requirement modal endpoints (`DocumentRequirementModalForm` exposes `name`, `description`, `is_mandatory`; omits `allowed_extensions`, `max_file_size_mb`, `display_order`). |
| `/requirements/`, `/requirements/<pk>/`, `/requests/`, `/requests/verification/`, `/requests/processing/`, `/settings/` | `GET` | Admin / Staff | **Legacy redirect routes**: `/requirements/` -> `/document-types/`; `/requests/*` -> `/document-management/`; `/settings/` -> `staff-edit` (for admin) or `dashboard` (for staff). `templates/office/settings.html`, `SettingsForm`, and `OfficePasswordChangeForm` are unused legacy artifacts. |
