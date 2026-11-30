# Interface Wireframes (Verified Flutter & Valex Screens)

**System:** Student Document Request, Processing, and Release Management System (Project 5)  
**Verification Basis:** Verified directly against `mobile/lib/screens/*.dart`, `mobile/lib/widgets/*.dart`, `backend/office/views.py`, `backend/office/forms.py`, and `backend/templates/office/**/*.html`.

---

## 1. Flutter Mobile Application — Navigation Flow

```mermaid
flowchart LR
  Login["1. LoginScreen"] -->|Student| Home["3. HomeDashboardScreen<br/>(HomeShell Tab 0 + FAB)"]
  Login -->|New Student| Register["2. RegisterScreen"]
  Register --> Home
  Home -->|Tap + FAB| Picker["4. DocumentPickerScreen"]
  Picker -->|Select COE/COG/TOR| NewReq["5. NewRequestScreen<br/>(Guidelines + Form + Files)"]
  NewReq -->|Submit + Upload| Detail["7. RequestDetailScreen"]
  Home -->|Tap Request Card| Detail
  Detail -->|Returned -> Replace File| Attach["6. AttachmentsScreen"]
  Attach -->|Resubmit| Detail
  Detail -->|View Detailed History| Hist["8. HistoryScreen"]
  Home -->|Bell Icon| Notif["9. NotificationsScreen"]
  Notif -->|Tap Item| Detail
  Home -->|HomeShell Tab 1| Prof["10. ProfileScreen"]

  Login -->|Staff / Admin| StaffQueue["11. RequestListScreen<br/>(staffMode=true)"]
  StaffQueue -->|Tap Request| StaffDetail["12. RequestDetailScreen<br/>(staffMode=true)"]
  StaffDetail -->|Staff| StaffAct["13a. StaffActionsScreen<br/>(Verify/Process/Release)"]
  StaffDetail -->|Admin| AdminAssign["13b. StaffActionsScreen<br/>(assignOnly=true)"]
```

---

## 2. Flutter Mobile Wireframes

### 2.1 Login & Registration (`login_screen.dart`, `register_screen.dart`, `auth_shell.dart`)
- `AuthShell` places the white form card inside a dark navy backdrop (`#121B3A`) with the `"Student Documents"` folder-shared brand footer centered **below** the card.
- `RegisterScreen` collects `username`, `first_name`, `last_name`, `student_number`, `course`, `year_level` dropdown, optional `email`/`contact_number`/`address`, `password`, and `password_confirm`. *(Does not include a `middle_name` input.)*

```text
+------------------------------------------+      +------------------------------------------+
|               Log in                     |      | <- Back                                  |
|  Request, track, and receive academic    |      |                Sign up                   |
|                records.                  |      | Create your student records account.     |
|                                          |      | [ Username                        ]      |
|  [ Username                       ]      |      | [ First name ]     [ Last name   ]       |
|  [ Password                  (eye)]      |      | [ Student number ] [ Course      ]       |
|                                          |      | [ Year level (Dropdown v)        ]       |
|         (       Log in       )           |      | [ Email (optional)               ]       |
|                                          |      | [ Contact (opt) ] [ Address (opt)]       |
|  Don't have an account? Register here!   |      | [ Password ] [ Confirm password ]        |
+------------------------------------------+      |        (       Sign up      )            |
      [Folder Icon] Student Documents             | Already have an account? Log in here!    |
                                                  +------------------------------------------+
```

### 2.2 Student Home Dashboard (`home_dashboard_screen.dart`, `greeting_header.dart`)
- `GreetingHeader` displays `"Good morning/afternoon/evening, <firstName>!"` and a subtitle containing `"<studentNumber> · <course> · <yearLevel>"` (joining whichever fields are non-empty).

```text
+------------------------------------------+
| Good morning, Liam!               (Bell) |
| 2026-00101 · BS Information Tech · 3rd   |
|                                          |
| +----------+ +----------+ +----------+   |
| | 2        | | 2        | | 1        |   |
| | Submitted| | In Prog. | | Released |   |
| +----------+ +----------+ +----------+   |
|                                          |
| My requests                              |
| [All] [Submitted] [Under Verif.] [For..] |
|                                          |
| +--------------------------------------+ |
| | [Doc] REQ-2026-00006     [Submitted] | |
| |       Transcript of Records       >  | |
| |       Nov 30, 2026 12:20 AM          | |
| +--------------------------------------+ |
| | [Doc] REQ-2026-00004     [Returned]  | |
| |       Certificate of Grades       >  | |
| |       Nov 30, 2026 12:18 AM          | |
| +--------------------------------------+ |
|                                          |
| [ Home ]         ( + )        [ Profile ]|
+------------------------------------------+
```

### 2.3 Document Picker & New Request (`document_picker_screen.dart`, `new_request_screen.dart`)
- `NewRequestScreen` shows an amber `_GuidelinesCard` with the document's `guidelines` and bulleted required/optional attachments (`allowed_extensions`, `max_file_size_mb`), a `1–5` copies stepper (backend validates `>= 1`), a multiline `purpose` field, per-requirement file pickers, optional extra file pickers, and **Submit request**.

### 2.4 Attachment Upload / Replacement (`attachments_screen.dart`)
- Displays per-requirement upload cards and overall mandatory progress bar (`Required files uploaded: X of Y`). Uploading a replacement appends a new `RequestAttachment` row on the backend and highlights the newest upload (`-uploaded_at`) in the card. For returned requests (`awaiting_student_correction == True`), the footer button calls `POST /api/requests/{id}/resubmit/` (**Resubmit for verification**).

### 2.5 Request Detail, Stepper & History (`request_detail_screen.dart`, `history_screen.dart`)
- Shows request header (`request_number`, `status`, `submitted_at`), plain-language status card, amber **Records Office remarks** (when returned for correction), green **Release instructions** (when `Ready for Release` or `Released`), red **Rejection reason** (when `Rejected`), request metadata, clickable **Attachments** list (Web opens file URL; non-web stub is a no-op), collapsible 5-step progress indicator, **Upload replacement file** / **Resubmit request** actions (when returned), and **View detailed history log** (`HistoryScreen`).

### 2.6 Notifications & Profile (`notifications_screen.dart`, `profile_screen.dart`)
- `NotificationsScreen` lists items ordered newest first; tapping marks the single notification read (`POST /api/notifications/{id}/read/`) and opens `RequestDetailScreen`. *(Does not include a `"Mark all read"` action calling `/read-all/`.)*
- `ProfileScreen` displays read-only role/ID card and editable `first_name`, `last_name`, `email`, `course`, `year_level`, `contact_number`, and `address` fields + **Log out** (`middle_name` and `photo` are not present).

### 2.7 Flutter Staff & Admin Views (`request_list_screen.dart`, `staff_actions_screen.dart`)
- Staff (`role="staff"`) see `Assigned requests` KPIs, search bar, status filter chips, and `StaffActionsScreen` (`Approve to processing`, `Return for corrections`, `Reject with reason`, `Mark Ready for Release`, `Reject during processing`, and `Record release` with `campus_pickup` / `authorized_representative`).
- Admin (`role="admin"`) see `All requests` KPIs and `StaffActionsScreen(assignOnly: true)` to assign/reassign `submitted` or `under_verification` requests to active `staff` users.

---

## 3. Valex Web Application Wireframes (`backend/templates/office/`)

### 3.1 Valex Office Shell, Sidebar & Dashboard (`includes/sidebar.html`, `dashboard.html`)

- **Sidebar Links (`sidebar.html`)**:
  - Visible to **Staff & Admin**: `Dashboard` (`/`), `Document Management` (`/document-management/`), `Reports` (`/reports/`), `Students` (`/students/`).
  - Visible to **Admin only**: `Staff` (`/staff/`), `Document Catalog` (`/document-types/`).
  - *Note:* **`Release Records` (`/releases/`) is NOT in `sidebar.html`** (explicitly asserted by `office/tests.py`); completed releases appear under `Document Management -> Released Record` (`?stage=released`), while `/releases/` and `/releases/<pk>/` remain reachable by direct URL.

```text
+--------------------+-----------------------------------------------------------------------+
| [Records Office]   | [=]  [ Search request number...                             (Search) ]|
|--------------------|-----------------------------------------------------------------------|
| > Dashboard        | Welcome back, Elena                         Monday, November 30, 2026 |
| > Document Mgmt    | Records Office overview of live document requests.                    |
| > Reports          |                                                                       |
| > Students         | +----------------+ +----------------+ +----------------+ +-----------+|
| > Staff     (Admin)| | Total Requests | | Pending Queue  | | Under Verif.   | | Released  ||
| > Doc Catalog (Adm)| |       7        | |       5        | |       1        | |     1     ||
|                    | +----------------+ +----------------+ +----------------+ +-----------+|
|                    | +----------------------------------+ +-------------------------------+|
|                    | | Requests by Status (ApexCharts)  | | Requests by Document Type     ||
|                    | | [Bar chart: Sub/Ver/Proc/Rdy/Rel]| | COE [====] 2 | COG [====] 2  ||
|                    | +----------------------------------+ | TOR [======] 3               ||
|                    |                                      +-------------------------------+|
|                    | +----------------------------------------+ +-------------------------+|
|                    | | Recent Document Requests [Search/Filter| | Recent Activities       ||
| [E] Elena Navarro  | | REQ-2026-00006 | Liam | TOR | Submitted| | • REQ-2026-00007 -> Rej ||
|     Administrator  | +----------------------------------------+ | • REQ-2026-00006 -> Sub ||
| [ Log out ]        |                                            +-------------------------+|
+--------------------+-----------------------------------------------------------------------+
```

### 3.2 Document Management Queues (`document_management.html`)
- Admin tabs: `All Requests`, `Assign` (`stage=triage`), `Released Record` (`stage=released`).
- Staff tabs: `All Requests`, `For Verification`, `For Processing`, `Ready for Release`, `Released Record`.
- Inline box header filters render the `document_type` dropdown (plus `status` dropdown on `All Requests`); `show_search_filters` and `show_sort_filter` are `False` in `DocumentManagementView`, while the top navbar search input filters by `q` (`request_number`).

### 3.3 Stage-Scoped Request Detail (`request_detail.html`)
- Left column: student/request card, `Uploaded requirements` checklist with **Complete** / **Incomplete** buttons (`RequestRequirementCheck`, unlocked once `Start verification` moves status to `under_verification`), `Attachments` list with click-to-preview modal (`<img>` for images, `<iframe>` for PDFs), and chronological `Request history` table.
- Right column: stage-conditional action cards:
  - `Assign` (`admin` + `stage=triage` + `status=submitted`): assign `staff` + routing notes.
  - `Verification` (`staff` + `stage=verification`): **Start verification** (`submitted`), then **Verify and move to processing** (requires `mandatory_requirements_complete()`), **Return to student for corrections** (requires remarks), or **Reject with reason** (requires reason).
  - `Processing` (`staff` + `stage=processing`): **Save processing note** + preset chips + **Mark Ready for Release** (requires release instructions).
  - `Ready for Release` (`staff` + `stage=ready`): **Confirm release** (`recipient_name`, `campus_pickup` or `authorized_representative`, `notes`) -> redirects to `/document-management/?stage=released`.

### 3.4 Release Records & Reports (`releases.html`, `release_detail.html`, `reports.html`)
- `/releases/` (direct URL, `StaffRequiredMixin`): searches by request number / student / recipient and filters by `delivery_method` (`campus_pickup`, `authorized_representative`, `courier`). `/releases/<pk>/` displays full immutable receipt info.
- `/reports/` (`StaffRequiredMixin`): shows global average turnaround hours (`submitted_at` -> `released_at`), total requests, status breakdown totals, and ApexCharts document-type donut chart.

### 3.5 Admin & Directory Views (`students.html`, `staff.html`, `document_types.html`)
- **Students (`/students/`):** Filters by `q` (username/name/student_number), `course`, and `year_level` (no active-status filter). Table columns: `Name | Email | Course | Year | Username | Account status | Actions` (`student_number` is omitted from the table and view modal). Admin gets **Add Student**, **Edit modal** (`student_edit_modal.html`), and **Deactivate/Activate**; Staff gets **View modal** (`record_view_modal.html`) only. `GET /students/<pk>/` redirects to `/students/`.
- **Staff (`/staff/` — Admin only):** Filters by `q` and `role` (`staff` / `admin`; no active-status filter). In-page **View** and **Edit** modals (`StaffForm` omits `middle_name`) plus status toggle (`admin` deactivation blocked). `GET /staff/<pk>/` redirects to `/staff/`.
- **Document Catalog (`/document-types/` — Admin only):** Table of document types (`code`, `name`, inline requirements summary, active status) with in-page **View** modal, **Edit** modal (`document_type_edit_modal.html`, omitting `processing_days` and `fee`), and **Manage Requirements** links/modals (`requirements_panel.html` exposes `name`, `description`, `is_mandatory`; omits `allowed_extensions`, `max_file_size_mb`, `display_order`). `GET /document-types/<pk>/` redirects to `/document-types/`.

---

## Appendix A: Unused / Legacy Client Files

- **Flutter unused screens:** `mobile/lib/screens/catalog_screen.dart`, `document_detail_screen.dart`, and `tracking_screen.dart` exist on disk from an earlier layout iteration and are unreferenced by `HomeShell`. Active flows use `DocumentPickerScreen` -> `NewRequestScreen` -> `RequestDetailScreen` -> `HistoryScreen`.
- **Valex unused/fallback templates:** `backend/templates/office/settings.html`, `requests.html`, `student_detail.html`, `staff_detail.html`, `document_type_detail.html`, `requirements.html`, `requirement_detail.html`, and `requirement_form.html` are superseded by `document_management.html`, list-page JS modals, and redirect views (`SettingsView`, `*DetailView`, `RequirementListView`).
