# Use-Case Model and Essential Use-Case Descriptions

**System:** Student Document Request, Processing, and Release Management System (Project 5)  
**Scope:** Reflects the exact implemented behavior across the Flutter Mobile Application (`mobile/`), Django REST Framework API (`/api/`), and Valex Web Office (`office/`).

---

## 1. Actors Summary

| Actor | Role Code | Primary Interface(s) | Verified System Scope |
| --- | --- | --- | --- |
| **Student** | `student` | Flutter Mobile App + DRF API | Self-registers and authenticates via Token Auth (blocked from Valex Web Office), updates profile, browses active document catalog and guidelines, submits requests, uploads/replaces attachments, resubmits returned requests, tracks statuses and `RequestHistory`, and reads notifications. |
| **Records Personnel** | `staff` | Valex Web Office + Flutter Staff Mode | Authenticates via Valex Session Auth or Flutter Token Auth, accesses assigned requests (`assigned_to = user`), previews attachments, verifies requirement checks (Valex), approves to processing, returns for corrections or rejects with reason, logs processing notes, marks ready with claiming instructions, and records permanent releases. Also inspects read-only Students directory, Release Records, and Reports in Valex. |
| **Administrator** | `admin` | Valex Web Office + Flutter Admin Mode | Manages `DocumentType` and `DocumentRequirement` catalog, manages Student and Staff accounts (admin accounts cannot be deactivated), views all requests, triages and assigns `Submitted` (and `Under Verification` via API) requests to active `staff` users, and monitors Dashboard, Release Records, and Reports. Cannot verify, process, or release requests. |

---

## 2. Use-Case Diagram

![Use Case Diagram](diagrams/use_case_diagram.png)

*Figure 1. Project 5 Use Case Diagram (`UC-01` through `UC-16`).*

---

## 3. Essential Use-Case Description Tables

### Table 2. `UC-01`: Register Student Account

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-01` |
| **Use-Case Name** | Register Student Account |
| **Actor(s)** | Student (unauthenticated visitor creating a student account) |
| **Description** | Allows a new student to register through the Flutter mobile app and receive an authenticated API token and provisioned profile. |
| **Preconditions** | Backend server is reachable; `username` and `student_number` do not already exist in `accounts_user` or `accounts_profile`. |
| **Main Flow** | 1. Student taps **Register here!** on `LoginScreen` to open `RegisterScreen`.<br>2. Student enters `username`, `first_name`, `last_name`, `student_number`, `course`, `year_level`, optional `email`/`contact_number`/`address`, `password` (`>= 8` chars), and `password_confirm`.<br>3. App submits `POST /api/auth/register/`.<br>4. `RegisterSerializer` validates password rules, uniqueness of `username` and `student_number`, creates `User(role="student")`, updates auto-created `Profile` (including optional `middle_name` if supplied via API), issues a DRF `Token`, and returns `{token, user}` (`201 Created`).<br>5. App saves token/user in `SharedPreferences` and navigates to `HomeDashboardScreen`. |
| **Alternate / Exception Flow** | - *E1 (Validation failure):* Duplicate `username`/`student_number`, mismatched passwords, blank `student_number`, or weak password returns `400 Bad Request` with field errors.<br>- *Note:* `RegisterScreen` in Flutter does not expose `middle_name` input even though `RegisterSerializer` accepts it. |
| **Postconditions** | Student `User`, `Profile`, and `authtoken_token` rows exist in PostgreSQL; student is logged into `HomeShell`. |

---

### Table 3. `UC-02`: Login / Logout (Token & Session)

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-02` |
| **Use-Case Name** | Login / Logout (Token & Session) |
| **Actor(s)** | Student, Records Personnel, Administrator |
| **Description** | Authenticates users on Flutter via DRF `TokenAuthentication` and on Valex Web Office via Django `SessionAuthentication`, and terminates active sessions on logout. |
| **Preconditions** | User account exists and has `is_active = True`. |
| **Main Flow** | 1. *(Flutter)* User enters `username` and `password` on `LoginScreen` and submits `POST /api/auth/login/`.<br>2. Server verifies credentials and `is_active`, issues/retrieves `authtoken_token`, and returns `{token, user}` (`200 OK`). `HomeShell` routes `student` to `HomeDashboardScreen` and `staff`/`admin` to `RequestListScreen(staffMode: true)`.<br>3. *(Valex Web)* Staff or Admin opens `/login/` and submits credentials with CSRF token. Server validates credentials, verifies `user.role != "student"`, creates Django session, and redirects to `/` (`Dashboard`).<br>4. *(Logout)* User submits `POST /api/auth/logout/` (`204 No Content`, deletes token) or Valex `POST /logout/` (clears session and redirects to `/login/`). |
| **Alternate / Exception Flow** | - *A1 (Student on Valex):* `OfficeLoginView` rejects student accounts with `"Students should use the mobile application."`<br>- *E1 (Bad credentials / inactive):* `LoginView` returns `400 Bad Request` (`"Invalid username or password."` or `"This account is disabled."`). |
| **Postconditions** | Valid DRF token or Django session is established on login, or deleted/cleared on logout. |

---

### Table 4. `UC-03`: View & Update User Profile

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-03` |
| **Use-Case Name** | View & Update User Profile |
| **Actor(s)** | Student, Records Personnel, Administrator |
| **Description** | Allows authenticated users to inspect account identity details and update editable contact/personal fields. |
| **Preconditions** | User is authenticated with a valid token (Flutter/API) or session (Admin editing staff in Valex). |
| **Main Flow** | 1. In Flutter, user opens the **Profile** tab (`ProfileScreen`) backed by `GET /api/auth/me/`.<br>2. App displays read-only role badge and `student_number` (students) or `employee_id` (staff/admin), plus editable text fields.<br>3. User updates `first_name`, `last_name`, `email`, `contact_number`, `address` (plus `course` and `year_level` for students) and taps **Save profile** (`PATCH /api/profile/me/`).<br>4. Server saves changes to `accounts_user` and `accounts_profile` and returns `UserSerializer` (`200 OK`). |
| **Alternate / Exception Flow** | - *E1 (Expired token):* Any `401 Unauthorized` clears `SharedPreferences` and redirects to `LoginScreen`.<br>- *Implementation Note:* `ProfileUpdateSerializer` does not expose `middle_name`, `ProfileScreen` submits `course`/`year_level` even for staff/admin, and `Profile.photo` has no upload widget in Flutter or Valex. |
| **Postconditions** | Updated `accounts_user` and `accounts_profile` values are persisted in PostgreSQL. |

---

### Table 5. `UC-04`: Browse Document Catalog & Guidelines

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-04` |
| **Use-Case Name** | Browse Document Catalog & Guidelines |
| **Actor(s)** | Student |
| **Description** | Enables students to view active document types (`COE`, `COG`, `TOR`, etc.), processing lead times, guidelines, and mandatory/optional file requirements prior to creating a request. |
| **Preconditions** | Student is authenticated; at least one `DocumentType` has `is_active = True`. |
| **Main Flow** | 1. Student taps the center **`+`** FAB in `HomeShell` to open `DocumentPickerScreen`.<br>2. App fetches `GET /api/document-types/` (server filters `is_active=True` for students) and renders cards showing `name`, `code`, and `processing_days`.<br>3. Student selects a document card to open `NewRequestScreen`.<br>4. `NewRequestScreen` refreshes catalog data (`GET /api/document-types/`) and renders `_GuidelinesCard` displaying official `guidelines` and all ordered `DocumentRequirement` rules (`is_mandatory`, `allowed_extensions`, `max_file_size_mb`, `description`). |
| **Alternate / Exception Flow** | - *A1 (Empty catalog):* Displays empty-state message when no active document types exist.<br>- *E1 (Network failure):* Shows retryable error state (`Catalog unavailable`). |
| **Postconditions** | Student views verified submission guidelines and attachment requirements for the selected document type. |

---

### Table 6. `UC-05`: Submit Request & Upload Attachments

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-05` |
| **Use-Case Name** | Submit Request & Upload Attachments |
| **Actor(s)** | Student |
| **Description** | Allows a student to submit a document request, receive a unique sequential `REQ-YYYY-NNNNN` tracking number, and upload validated supporting files. |
| **Preconditions** | Student is authenticated; target `DocumentType` is active; student holds valid files matching requirement `allowed_extensions` (`pdf,jpg,jpeg,png`) and `max_file_size_mb` (`5 MB`). |
| **Main Flow** | 1. On `NewRequestScreen`, student chooses `copies` (`1–5` in Flutter UI stepper; `>= 1` on backend) and enters `purpose`.<br>2. For each mandatory `DocumentRequirement` (and optional extra files), student selects files via `AttachmentPicker`. Client validates extension and size locally.<br>3. Student taps **Submit request** once `purpose` and all mandatory files are selected.<br>4. App executes `POST /api/requests/` (`{document_type, copies, purpose}`). `DocumentRequest.create_for_student()` generates unique `REQ-YYYY-NNNNN`, sets `status="submitted"`, writes initial `RequestHistory`, and creates `"Request submitted"` `Notification` (`201 Created`).<br>5. App uploads each picked file sequentially to `POST /api/requests/{id}/attachments/` (`multipart/form-data`). Server runs `validate_uploaded_file()`, stores files in `media/attachments/<request_number>/`, creates `RequestAttachment` rows, and opens `RequestDetailScreen`. |
| **Alternate / Exception Flow** | - *A1 (Direct API post-upload):* Additional files can be uploaded to `/api/requests/{id}/attachments/` while status is `submitted` or `under_verification`.<br>- *A2 (Replacement behavior):* Calling `attachments/` appends a new `RequestAttachment` row rather than deleting older files; Flutter `AttachmentsScreen` highlights the newest upload (`-uploaded_at`).<br>- *E1:* `copies < 1`, blank `purpose`, inactive `DocumentType`, bad extension, or oversized file returns `400 Bad Request`. Staff/Admin attempting submission receive `403 Forbidden`. |
| **Postconditions** | `DocumentRequest`, `RequestAttachment`, `RequestHistory`, and `Notification` records exist in PostgreSQL; files exist on disk under `media/attachments/<request_number>/`. |

---

### Table 7. `UC-06`: Resubmit Returned Request & Files

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-06` |
| **Use-Case Name** | Resubmit Returned Request & Files |
| **Actor(s)** | Student |
| **Description** | Lets a student upload replacement attachments on a request flagged for correction and resubmit it to verification under the same `REQ-YYYY-NNNNN` number. |
| **Preconditions** | Request belongs to the student, has `status="submitted"`, and has `awaiting_student_correction = True`. |
| **Main Flow** | 1. Student opens the returned request in `RequestDetailScreen` and inspects the amber **Records Office remarks** alert (`correction_remarks`).<br>2. Student taps **Upload replacement file** (`AttachmentsScreen`), selects a clear file for the requirement, and uploads via `POST /api/requests/{id}/attachments/`.<br>3. Student taps **Resubmit for verification** (or **Resubmit request** on `RequestDetailScreen`), calling `POST /api/requests/{id}/resubmit/`.<br>4. `DocumentRequest.resubmit_corrections()` confirms every mandatory `DocumentRequirement` has an attachment, clears `awaiting_student_correction = False`, transitions `submitted -> under_verification`, logs `RequestHistory`, and creates notifications for the assigned staff member and student (`200 OK`). |
| **Alternate / Exception Flow** | - *A1 (No new file needed):* If existing uploaded files already satisfy requirements, student taps **Resubmit request** directly.<br>- *E1:* Missing mandatory attachment or `awaiting_student_correction == False` returns `400 Bad Request`. Non-owners receive `403`/`404`. |
| **Postconditions** | Request returns to `under_verification` with `awaiting_student_correction = False` and updated attachment list. |

---

### Table 8. `UC-07`: Track Request Status & Audit History

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-07` |
| **Use-Case Name** | Track Request Status & Audit History |
| **Actor(s)** | Student (own requests), Records Personnel (assigned requests), Administrator (all requests) |
| **Description** | Displays live request status, stage stepper, uploaded files, claiming instructions or rejection reasons, and the chronological audit log. |
| **Preconditions** | User is authenticated and authorized by queryset/object scoping for the target request. |
| **Main Flow** | 1. User locates a request in `HomeDashboardScreen` (with status filter chips), `RequestListScreen`, or Valex `Document Management` and opens `GET /api/requests/{id}/` (or `/requests/<pk>/`).<br>2. Client displays tracking number, status pill, summary explanation, release instructions banner (`Ready for Release` / `Released`), rejection reason (`Rejected`), attachments (clickable on Chrome Web and Valex preview modal), and progress stepper.<br>3. User taps **View detailed history log** (`HistoryScreen`, calling `GET /api/requests/{id}/history/`) or inspects **Request history** in Valex to review every `from_status -> to_status`, actor, timestamp, and remark. |
| **Alternate / Exception Flow** | - *E1 (Unauthorized scope):* Student requesting another student's ID receives `404 Not Found`; unassigned staff receives `404 Not Found` (API) or `403 Forbidden` (Valex).<br>- *Platform Note:* Opening/downloading attachment links in Flutter works on Web (`open_link_web.dart`), while `open_link_stub.dart` is a no-op on non-web mobile targets. |
| **Postconditions** | Current state and immutable chronological `RequestHistory` are displayed accurately from PostgreSQL. |

---

### Table 9. `UC-08`: View & Mark Notifications Read

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-08` |
| **Use-Case Name** | View & Mark Notifications Read |
| **Actor(s)** | Student, Records Personnel, Administrator |
| **Description** | Delivers in-app alerts generated by submission, assignment, return for corrections, resubmission, and workflow status changes, and tracks read state. |
| **Preconditions** | User is authenticated. |
| **Main Flow** | 1. In Flutter, user taps the unread-count bell icon (`NotificationsButton`) to open `NotificationsScreen` (`GET /api/notifications/`).<br>2. App displays unread and read notification items ordered newest first.<br>3. User taps an item; app calls `POST /api/notifications/{id}/read/` (`is_read = True`) and navigates to `RequestDetailScreen` if `request` is present. |
| **Alternate / Exception Flow** | - *A1 (API bulk read):* `POST /api/notifications/read-all/` marks all unread notifications for the caller read (`{"updated": int}`), though Flutter `ApiClient` does not expose a button for `read-all`.<br>- *A2 (Valex Web):* Valex navbar displays an unread count badge (`unread_notifications_count`) linking to `document-management`, without a dedicated Valex notifications inbox page.<br>- *E1:* Accessing another user's notification returns `404 Not Found`. |
| **Postconditions** | Selected notification `is_read` changes to `True` in `notifications_notification`. |

---

### Table 10. `UC-09`: Triage & Assign Submitted Requests

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-09` |
| **Use-Case Name** | Triage & Assign Submitted Requests |
| **Actor(s)** | Administrator |
| **Description** | Allows an administrator to assign incoming `Submitted` requests (or reassign `Under Verification` via API/Flutter) to an active Records Personnel user. |
| **Preconditions** | Authenticated as `admin`; at least one active user with `role="staff"` exists. |
| **Main Flow** | 1. Administrator opens Valex **Document Management -> Assign** tab (`/document-management/?stage=triage`) or opens a request in Flutter Admin mode and taps **Assign records personnel**.<br>2. Administrator selects an active `staff` user (`AssignForm` and `/api/staff/` exclude `admin` and inactive accounts) and enters optional routing `notes`.<br>3. Submission triggers `/requests/<pk>/` (`action="assign"`) or `POST /api/requests/{id}/assign/`.<br>4. `DocumentRequest.assign_to()` deactivates any prior active `StaffAssignment`, creates a new `StaffAssignment(is_active=True)`, sets `assigned_to`, writes `RequestHistory`, and notifies the assigned staff user. |
| **Alternate / Exception Flow** | - *A1 (Same staff):* Re-submitting to the currently active staff updates assignment notes without duplicate history or notification.<br>- *A2 (Valex vs API status rule):* Valex `triage` restricts assignment to `status="submitted"`, whereas `assign_to()` and Flutter `RequestDetailScreen` also permit reassignment during `under_verification`.<br>- *E1:* Non-admin callers receive `403 Forbidden`; assigning an admin/inactive user or a `for_processing`/`released`/`rejected` request returns `400 Bad Request`. |
| **Postconditions** | Active `StaffAssignment` and `DocumentRequest.assigned_to` link the request to the selected clerk. |

---

### Table 11. `UC-10`: View Assigned Queue & Attachments

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-10` |
| **Use-Case Name** | View Assigned Queue & Attachments |
| **Actor(s)** | Records Personnel |
| **Description** | Restricts Records Personnel work queues strictly to requests assigned to them (`assigned_to = user`) and lets them preview uploaded files. |
| **Preconditions** | Authenticated as `staff`. |
| **Main Flow** | 1. Staff opens Valex **Document Management** (`/document-management/?stage=<stage>`, where `<stage>` is `verification`, `processing`, `ready`, `released`, or `all`) or Flutter `RequestListScreen`.<br>2. Server scopes queryset strictly to `assigned_to = request.user` (`scope_requests_for_user` / `DocumentRequestViewSet.get_queryset`).<br>3. Staff filters by stage/status, document type, or search terms and opens a request.<br>4. In Valex `/requests/<pk>/`, staff clicks attachment cards to preview images (`<img>`) or PDFs (`<iframe>`) inside the modal viewer or download them. |
| **Alternate / Exception Flow** | - *E1 (Unassigned access):* Accessing an unassigned request returns `403 Forbidden` in Valex (`staff_can_handle`) and `404 Not Found` in DRF API queryset lookup. |
| **Postconditions** | Staff accesses only their assigned requests and inspects uploaded requirement attachments. |

---

### Table 12. `UC-11`: Verify Requirements, Return, or Reject

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-11` |
| **Use-Case Name** | Verify Requirements, Return, or Reject |
| **Actor(s)** | Records Personnel (assigned to the request) |
| **Description** | Evaluates uploaded requirements and advances valid requests to processing, returns deficient requests for student correction, or rejects ineligible requests with a mandatory reason. |
| **Preconditions** | Request is assigned to the acting `staff` user and in `submitted` or `under_verification` status. |
| **Main Flow** | 1. *(Valex)* Staff clicks **Start verification** (`submitted -> under_verification`), setting `verified_at`.<br>2. *(Valex)* Staff marks each `DocumentRequirement` **Complete** or **Incomplete** (with mandatory remarks), creating/updating `RequestRequirementCheck` rows and `RequestHistory`.<br>3. *(Approve)* Staff enters optional remarks and clicks **Verify and move to processing** (`action="accept"` in Valex; `POST /api/requests/{id}/verify/` with `decision="accept"` in Flutter). Server transitions status to `for_processing`, sets `processed_at`, appends `RequestHistory`, and notifies the student. |
| **Alternate / Exception Flow** | - *A1 (Return for Corrections):* Staff provides mandatory remarks and clicks **Return to student for corrections** (`action="return_correction"` / `POST /api/requests/{id}/return-for-correction/`). Status sets to `submitted` with `awaiting_student_correction = True`, preserving `review_notes`, writing history, and notifying the student.<br>- *A2 (Reject):* Staff provides mandatory reason and clicks **Reject with reason** (`action="reject"` / `POST /api/requests/{id}/verify/` with `decision="reject"` / `POST /api/requests/{id}/status/`). Status becomes `rejected` (`rejected_at` set, `rejection_reason` saved).<br>- *Valex vs API Difference:* Valex enforces `Start verification` and `mandatory_requirements_complete()` (`RequestRequirementCheck`) before approving, whereas API `verify/` auto-transitions `submitted -> under_verification -> for_processing` without requiring `RequestRequirementCheck` records. |
| **Postconditions** | Request advances to `for_processing`, returns to `submitted` awaiting correction, or closes as `rejected`. |

---

### Table 13. `UC-12`: Process Request & Mark Ready

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-12` |
| **Use-Case Name** | Process Request & Mark Ready |
| **Actor(s)** | Records Personnel (assigned to the request) |
| **Description** | Logs internal processing progress while physical/registrar preparation occurs outside the system, and transitions the request to `Ready for Release` with student claiming instructions. |
| **Preconditions** | Request is assigned to the acting `staff` user and in `for_processing` status. |
| **Main Flow** | 1. Staff opens the request in Valex **For Processing** (`?stage=processing`) or Flutter `StaffActionsScreen`.<br>2. *(Optional)* In Valex, staff saves internal notes via `ProcessingNoteForm` (`action="remark"`), logging `RequestHistory` without changing status.<br>3. Staff enters release instructions (Valex provides quick chips such as `"Window 2 · Bring valid school ID"`) and clicks **Mark Ready for Release** (`action="mark_ready"` or `POST /api/requests/{id}/status/` with `status="ready_for_release"`).<br>4. Server transitions `for_processing -> ready_for_release`, saves `ready_at` and `review_notes`, logs `RequestHistory`, and notifies the student with the release instructions. |
| **Alternate / Exception Flow** | - *A1 (Reject in Processing):* DRF API (`/status/`) and Flutter `StaffActionsScreen` allow rejecting from `for_processing` with a mandatory reason; Valex `request_detail.html` exposes rejection only in the verification stage.<br>- *E1:* Valex rejects `mark_ready` when instructions are empty; API `StatusUpdateSerializer` allows blank notes (Flutter supplies a default message if blank). |
| **Postconditions** | Request status is `ready_for_release`; student immediately sees the **Release instructions** card in Flutter. |

---

### Table 14. `UC-13`: Record Permanent Document Release

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-13` |
| **Use-Case Name** | Record Permanent Document Release |
| **Actor(s)** | Records Personnel (assigned to the request) |
| **Description** | Finalizes a ready request by capturing claimant details and claiming method into an immutable `ReleaseRecord`. |
| **Preconditions** | Request is assigned to the acting `staff` user and in `ready_for_release` status. |
| **Main Flow** | 1. Staff opens the request in Valex **Ready for Release** (`?stage=ready`) or Flutter `StaffActionsScreen`.<br>2. Staff selects `delivery_method` (`campus_pickup` or `authorized_representative` in UI; `courier` also accepted via API), verifies/enters `recipient_name`, and adds optional `notes`.<br>3. Staff submits **Confirm release** (`action="release"` or `POST /api/requests/{id}/release/`).<br>4. `DocumentRequest.record_release()` sets `status="released"`, stamps `released_at`, inserts `ReleaseRecord`, writes `RequestHistory`, and notifies the student. Valex redirects to `/document-management/?stage=released`. |
| **Alternate / Exception Flow** | - *E1:* Blank `recipient_name` or invalid request status fails validation (`400 Bad Request`).<br>- *E2:* Attempting `ReleaseRecord.delete()` raises `PermissionDenied`.<br>- *UI Note:* `courier` is defined on `ReleaseRecord.DeliveryMethod` and filterable on `/releases/`, `/api/releases/`, and accepted by `POST /api/requests/{id}/release/`, but is omitted from Valex `ReleaseForm` and Flutter `StaffActionsScreen` dropdowns. |
| **Postconditions** | Request reaches terminal `released` status linked 1:1 with a non-deletable `ReleaseRecord`. |

---

### Table 15. `UC-14`: Manage Document Types & Requirements

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-14` |
| **Use-Case Name** | Manage Document Types & Requirements |
| **Actor(s)** | Administrator |
| **Description** | Configures requestable academic document types (`COE`, `COG`, `TOR`, etc.) and their required/optional attachment rules. |
| **Preconditions** | Authenticated as `admin`. |
| **Main Flow** | 1. Administrator opens **Document Catalog** (`/document-types/`) in Valex.<br>2. Administrator creates or edits a `DocumentType` (`code`, `name`, `description`, `guidelines`, `is_active`) via modal/page forms.<br>3. Using the in-page requirements modal, Administrator adds, edits, or deletes `DocumentRequirement` items (`name`, `description`, `is_mandatory`).<br>4. Changes take effect immediately on `GET /api/document-types/` for Flutter students. |
| **Alternate / Exception Flow** | - *A1 (Safe delete):* Deleting a `DocumentType` that has linked `DocumentRequest` rows sets `is_active = False` instead of deleting; unreferenced types are hard-deleted.<br>- *A2 (API vs Valex fields):* `processing_days` and `fee` on `DocumentType` and `allowed_extensions`, `max_file_size_mb`, `display_order` on `DocumentRequirement` are editable via DRF API (`/api/document-types/`, `/api/document-requirements/`) and Django Admin, but omitted from Valex `DocumentTypeForm` and `DocumentRequirementModalForm`.<br>- *E1:* Non-admin users receive `403 Forbidden`; duplicate `code` or duplicate requirement `(document_type, name)` fails validation. |
| **Postconditions** | Updated document catalog and requirement records are persisted in `catalog_documenttype` and `catalog_documentrequirement`. |

---

### Table 16. `UC-15`: Manage Staff & Student Accounts

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-15` |
| **Use-Case Name** | Manage Staff & Student Accounts |
| **Actor(s)** | Administrator (full management); Records Personnel (read-only view of Students directory) |
| **Description** | Enables administrators to create, search, filter, update, and activate/deactivate student and records personnel accounts in Valex. |
| **Preconditions** | Authenticated as `admin` (or `staff` for read-only `/students/` browsing). |
| **Main Flow** | 1. Administrator opens **Students** (`/students/`) or **Staff** (`/staff/`).<br>2. Admin filters Students (`q`, `course`, `year_level`) or Staff (`q`, `role`) and views/edits records via in-page modals (`/students/new/`, `/students/<pk>/edit/`, `/staff/new/`, `/staff/<pk>/edit/`). Creating a student auto-allocates `STU-NNNNN`; creating staff requires unique `employee_id`.<br>3. Admin toggles account status (`/students/<pk>/status/` or `/staff/<pk>/status/`) to deactivate or reactivate login access while preserving historical requests. |
| **Alternate / Exception Flow** | - *A1 (Staff read-only):* `staff` users can view `/students/` details modal, but `/students/new/`, `/edit/`, `/status/` and all `/staff/` routes return `403 Forbidden`.<br>- *E1:* Deactivating an `admin` account is blocked (`"Administrator accounts cannot be deactivated."`).<br>- *Navigation Note:* `StudentDetailView` and `StaffDetailView` redirect `GET` requests back to their list views where JS view/edit modals render. |
| **Postconditions** | Account credentials, profile fields, and `is_active` flags are updated in `accounts_user` and `accounts_profile`. |

---

### Table 17. `UC-16`: View Dashboard, Releases & Reports

| Attribute | Specification |
| --- | --- |
| **Use-Case ID** | `UC-16` |
| **Use-Case Name** | View Operational Dashboard, Releases & Reports |
| **Actor(s)** | Administrator, Records Personnel |
| **Description** | Provides live operational visibility into request KPIs, status and document-type charts, permanent release transaction logs, and turnaround statistics computed directly from PostgreSQL. |
| **Preconditions** | Authenticated as `admin` or `staff`. |
| **Main Flow** | 1. User opens Valex **Dashboard** (`/`) to view 4 KPI cards (`Total Document Requests`, `Pending Queue`, `Under Verification` / `For Processing`, `Released This Month`), ApexCharts status breakdown, document-type progress bars, recent request filter table, and `Recent Activities` feed.<br>2. User opens **Reports** (`/reports/` or `GET /api/reports/summary/`) to inspect total requests, pending queue, monthly releases, average turnaround hours (`released_at - submitted_at`), and volume donut chart.<br>3. User accesses **Release Records** (`/releases/` or `/releases/<pk>/` via direct URL, or `GET /api/releases/`) to search/filter completed releases by `delivery_method`, `request_number`, or `recipient_name`. |
| **Alternate / Exception Flow** | - *Role Scope Nuance:* Dashboard KPIs/charts/table scope to `assigned_to = user` for `staff` and global for `admin` (though `recent_activities` queries global `RequestHistory`), whereas `/reports/`, `/api/reports/summary/`, `/releases/`, and `/api/releases/` return office-wide records for both `staff` and `admin`.<br>- *Navigation Note:* `Release Records` is not linked in `sidebar.html`; staff/admin reach `/releases/` directly by URL or use `Document Management -> Released Record`.<br>- *E1:* Students receive `302` redirect (Valex) or `403 Forbidden` (API). |
| **Postconditions** | Live operational metrics and read-only release records are rendered accurately from PostgreSQL. |
