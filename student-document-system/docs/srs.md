# Software Requirements Specification

## 1. Purpose

Specify the Student Document Request, Processing, and Release Management System (Project 5) so implementers and evaluators can check the working software against the capstone brief.

## 2. Users

| Role | Description |
| --- | --- |
| Student | Requests documents, uploads requirements, tracks status |
| Records personnel | Verifies files, processes, assigns, records release |
| Administrator | Manages catalog and staff accounts; may also process requests |

## 3. Functional requirements

| ID | Requirement |
| --- | --- |
| FR-01 | Students register with username, password, name, student number, course, and year level. |
| FR-02 | All users authenticate with DRF Token Authentication. Staff also use Django session login on the Valex office. |
| FR-03 | Students update their own profile. |
| FR-04 | The catalog lists active document types, guidelines, processing days, and requirements. |
| FR-05 | A student submits a request (type, copies ≥ 1, purpose) and receives `REQ-YYYY-NNNNN`. |
| FR-06 | Students upload PDF/JPG/PNG files within the size and extension rules. Uploads are allowed only while status is Submitted or Under Verification. |
| FR-07 | Staff review completeness and accept or reject. Rejection requires notes. |
| FR-08 | Allowed transitions: Submitted → Under Verification → For Processing → Ready for Release → Released. Rejection is allowed from verification/processing. Illegal jumps return HTTP 400. |
| FR-09 | Staff may assign a request to an active staff/admin account. |
| FR-10 | Each transition writes history (from, to, notes, actor, timestamp). |
| FR-11 | Release stores recipient name, delivery method, staff, and timestamp. |
| FR-12 | Students receive in-app notifications on status changes. |
| FR-13 | Students see release instructions when a request is ready or released. |
| FR-14 | The office dashboard shows live queue counts and recent requests. |
| FR-15 | Reports show volume by type/status and turnaround for released requests. |
| FR-16 | Administrators create/edit document types, requirements, and staff accounts. Students cannot use the web office. |
| FR-17 | Students see only their own requests. Staff/admin see all requests. |

## 4. Non-functional requirements

| ID | Requirement |
| --- | --- |
| NFR-01 | PostgreSQL is the database (local cluster on port 5433 in development). |
| NFR-02 | Valex is the web admin template. It is not replaced by another theme. |
| NFR-03 | APIs are documented with OpenAPI/Swagger. |
| NFR-04 | Passwords meet Django validators (minimum 8 characters). |
| NFR-05 | Tokens are stored on the device with `shared_preferences`. 401 responses log the user out. |
| NFR-06 | The Flutter app must call live APIs; hardcoded request lists are not acceptable. |

## 5. External interfaces

- Flutter → `http://10.0.2.2:8000/api` on Android emulator, `http://127.0.0.1:8000/api` on Chrome
- Browser office → `http://127.0.0.1:8000/`
- Swagger → `http://127.0.0.1:8000/api/docs/`
