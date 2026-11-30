# Representative Sample Records and End-to-End Demonstration Guide

**System:** Student Document Request, Processing, and Release Management System (Project 5)  
**Data Policy:** All accounts, names, student/employee numbers, addresses, and attachments below are **100% synthetic demo-only data** seeded via `python manage.py seed_demo_data --reset`.

---

## 1. Safe Demo Accounts & Roles

| Role | Username | Password | Full Name | Identifier / Metadata | Where to Log In |
| --- | --- | --- | --- | --- | --- |
| **Administrator** | `admin` | `AdminPass123` | Elena Navarro | Employee ID: `ADM-2026-001` | Valex Web (`http://127.0.0.1:8000/login/`) & Flutter Admin Mode |
| **Records Personnel (1)** | `records_clerk1` | `StaffPass123` | Marco Santos | Employee ID: `EMP-2026-001` | Valex Web & Flutter Staff Mode |
| **Records Personnel (2)** | `records_clerk2` | `StaffPass123` | Clarisse Mendoza | Employee ID: `EMP-2026-002` | Valex Web & Flutter Staff Mode |
| **Student (1 — Primary)** | `student_demo1` | `StudentPass123` | Liam Gabriel Villanueva | Student No.: `2026-00101` · `BS Information Technology` (`3rd_year`) | Flutter Mobile App (`http://127.0.0.1:5173/` or Android) |
| **Student (2)** | `student_demo2` | `StudentPass123` | Camille Joy Bautista | Student No.: `2026-00102` · `BS Computer Science` (`4th_year`) | Flutter Mobile App |
| **Student (3 — Graduate)** | `student_demo3` | `StudentPass123` | Rafael Miguel Soriano | Student No.: `2022-00418` · `BS Accountancy` (`graduate`) | Flutter Mobile App |

> **Reset command before a presentation:**  
> `cd student-document-system\backend && .\venv\Scripts\python.exe manage.py seed_demo_data --reset`

---

## 2. Seeded Catalog & Representative Sample Records

### 2.1 Active Document Catalog (`catalog_documenttype` & `catalog_documentrequirement`)

| Code | Document Name | Lead Time | Required Attachments (`pdf, jpg, jpeg, png`, max 5 MB) |
| --- | --- | --- | --- |
| `coe` | Certificate of Enrollment | 3 working days | 1. `Valid school ID` (Mandatory) |
| `cog` | Certificate of Grades | 5 working days | 1. `Valid school ID` (Mandatory) |
| `tor` | Transcript of Records | 7 working days | 1. `Valid government or school ID` (Mandatory)<br>2. `Clearance or authorization` (Mandatory) |

### 2.2 Representative Document Requests (`records_documentrequest`)

| Request No. | Student | Document | Copies | Status (`awaiting_correction`) | Assigned To | Attached Sample Files (`media/attachments/<REQ>/`) | Demo Purpose |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `REQ-2026-00001` | `student_demo1` | COE | 2 | `Released` (`False`) | `records_clerk1` | `sample_school_id_villanueva.png` | Shows complete history + immutable `ReleaseRecord` (`Student Pickup`). |
| `REQ-2026-00002` | `student_demo2` | COG | 1 | `Ready for Release` (`False`) | `records_clerk1` | `sample_school_id_bautista.pdf` | Ready for `records_clerk1` to demonstrate **Confirm release**. |
| `REQ-2026-00003` | `student_demo3` | TOR | 2 | `For Processing` (`False`) | `records_clerk2` | `sample_gov_id_soriano.pdf`, `sample_clearance_soriano.pdf` | Ready for `records_clerk2` to log a processing note and **Mark Ready for Release**. |
| `REQ-2026-00004` | `student_demo1` | COG | 1 | `Submitted` (`True` — *Returned for Corrections*) | `records_clerk1` | `sample_cropped_id_villanueva.png` | Ready for `student_demo1` to upload a replacement ID and **Resubmit request**. |
| `REQ-2026-00005` | `student_demo2` | TOR | 1 | `Under Verification` (`False`) | `records_clerk2` | `sample_school_id_bautista.png`, `sample_clearance_bautista.pdf` | Ready for `records_clerk2` to preview attachments, check requirements, and verify. |
| `REQ-2026-00006` | `student_demo1` | TOR | 1 | `Submitted` (`False`) | *Unassigned* | `sample_id_villanueva_tor.png`, `sample_clearance_villanueva.pdf` | Ready for **Admin triage/assignment** (`admin` assigns to `records_clerk1`). |
| `REQ-2026-00007` | `student_demo3` | COE | 1 | `Rejected` (`False`) | `records_clerk1` | `sample_alumni_id_soriano.pdf` | Demonstrates **Rejected** state with explicit reason shown to student. |

### 2.3 Ready-to-Upload Sample Attachments on Disk

Stored in `student-document-system/docs/sample-attachments/`:
- `sample_school_id.png` — Synthetic student ID card image (PNG)
- `sample_clearance_form.pdf` — Synthetic 1-page clearance PDF document

---

## 3. Step-by-Step End-to-End Demonstration Guide

### Pre-Demo Startup
1. Start PostgreSQL 16 + Django backend:
   ```bat
   cd "c:\MOBILE APPDEV\student-document-system\backend"
   start_backend.bat
   ```
2. Launch Flutter in Chrome:
   ```powershell
   $env:Path = "$env:LOCALAPPDATA\flutter\bin;$env:Path"
   cd "c:\MOBILE APPDEV\student-document-system\mobile"
   flutter run -d chrome --web-hostname 127.0.0.1 --web-port 5173
   ```
3. Open Browser Tab 1 at `http://127.0.0.1:5173/` (Flutter) and Browser Tab 2 at `http://127.0.0.1:8000/login/` (Valex Web Office).

### Part A — Student Workflow (Flutter Mobile App)

| Step | Action | Screen | Expected Result |
| --- | --- | --- | --- |
| **A1** | Log in as `student_demo1` / `StudentPass123`. | `LoginScreen` -> `HomeDashboardScreen` | Dashboard loads live KPI counts and existing requests from PostgreSQL. |
| **A2** | Tap center **`+`** FAB -> select **Certificate of Enrollment (COE)**. | `DocumentPickerScreen` -> `NewRequestScreen` | Displays official COE guidelines and `Valid school ID` requirement (`PDF/JPG/PNG`, `<= 5 MB`). |
| **A3** | Set copies to `1`, enter purpose `"Scholarship renewal"`, attach `docs/sample-attachments/sample_school_id.png`, and tap **Submit request**. | `NewRequestScreen` -> `RequestDetailScreen` | Creates `REQ-2026-00008` (`Submitted`), saves file under `media/attachments/REQ-2026-00008/`, writes `RequestHistory` & notification. |
| **A4** | *(Corrections Demo)* Open `REQ-2026-00004`, tap **Upload replacement file**, pick `sample_school_id.png`, and tap **Resubmit for verification**. | `RequestDetailScreen` -> `AttachmentsScreen` | Appends replacement file cleanly (shown first on card), transitions back to `Under Verification`, and notifies `records_clerk1`. |

### Part B — Administrator Workflow (Valex Web Office)

| Step | Action | Screen | Expected Result |
| --- | --- | --- | --- |
| **B1** | Log in at `http://127.0.0.1:8000/login/` as `admin` / `AdminPass123`. | Valex `Dashboard` | Shows office-wide KPIs, ApexCharts status chart, document-type progress bars, and activity log. |
| **B2** | Open **Document Management -> Assign** (`?stage=triage`), click **Assign** on `REQ-2026-00008`, select `Marco Santos (records_clerk1)`, enter routing notes, and submit. | `document_management.html` -> `request_detail.html` | Assigns `records_clerk1`, writes `StaffAssignment` & `RequestHistory`, and notifies `records_clerk1`. |
| **B3** | Briefly inspect **Document Catalog** (`/document-types/`) and **Staff** (`/staff/`), then log out (`Yes, log out`). | `document_types.html`, `staff.html` | Shows modal-driven catalog/requirements CRUD and protected active `admin` accounts. |

### Part C — Records Personnel Workflow (Valex Web Office)

| Step | Action | Screen | Expected Result |
| --- | --- | --- | --- |
| **C1** | Log in at `/login/` as `records_clerk1` / `StaffPass123`. Open **Document Management -> For Verification**. | `document_management.html` | Queue displays only requests assigned to `records_clerk1` (`REQ-2026-00008` visible; `records_clerk2` requests hidden). |
| **C2** | Open `REQ-2026-00008`, preview `sample_school_id.png` in the modal viewer, click **Start verification**, mark `Valid school ID` **Complete**, and click **Verify and move to processing**. | `request_detail.html` | Transitions `Submitted -> Under Verification -> For Processing`; student receives status notification. |
| **C3** | Save processing note (`"COE prepared and signed by Registrar"`), click preset **`Window 2 · Bring valid school ID`**, and click **Mark Ready for Release**. | `request_detail.html` (`stage=ready`) | Transitions `For Processing -> Ready for Release`, sets `ready_at`, and sends student claiming instructions. |
| **C4** | Confirm `Receiving person` (`Liam Gabriel Villanueva`), select `Student Pickup (In-Person)`, add note `"Claimed with school ID"`, and click **Confirm release**. | `request_detail.html` -> `document_management.html?stage=released` | Creates immutable `ReleaseRecord` and redirects to the **Released Record** queue tab (searchable `/releases/` is also accessible by direct URL). |
| **C5** | Open **Reports** (`/reports/`) in the sidebar. | `reports.html` | Updates average turnaround hours and status/type statistics directly from PostgreSQL. |

### Part D — Student Verification (Flutter) & Negative Checks

- **Flutter Verification:** Refresh Home or tap the **Bell** icon (`NotificationsScreen`) as `student_demo1` -> tap notification -> `REQ-2026-00008` shows `Released`, complete 5-step stepper, and **View detailed history log**.
- **Negative Checks:**
  1. Attempt student login (`student_demo1`) on `/login/` -> blocked with `"Students should use the mobile application."`
  2. Upload disallowed file type (`.exe`) or oversized file -> rejected (`400 Bad Request` / Flutter size validation).
  3. Open `/requests/<id>/` assigned to `records_clerk1` while logged in as `records_clerk2` -> `403 Forbidden`.
  4. Verify `admin` request detail in Valex shows only triage assignment (no verify/process/release actions).
  5. Open `REQ-2026-00007` in Flutter -> displays `Rejected` status with rejection reason and no upload/resubmit controls.

---

## 4. Seeded Data Baseline Summary

After `python manage.py seed_demo_data --reset`, PostgreSQL holds: `6` users (`1` admin, `2` staff, `3` students), `3` document types (`coe`, `cog`, `tor`), `4` requirements, `7` requests (`REQ-2026-00001`–`00007`), `10` attachments, `6` requirement checks, `6` staff assignments, `1` release record, `33` history rows, and `28` notifications. *(Do not run `--reset` against non-demo data as it clears users, requests, notifications, tokens, and `media/attachments/`.)*
