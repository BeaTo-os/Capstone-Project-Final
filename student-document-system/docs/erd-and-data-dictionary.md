# Entity Relationship Diagram (ERD) and Data Dictionary

**Database Engine:** PostgreSQL 16 (`student_document_db` on `127.0.0.1:5433`)  
**Verification Basis:** Inspected directly from Django models (`accounts`, `catalog`, `records`, `notifications`, `authtoken`) and Django PostgreSQL DDL output (`manage.py sqlmigrate`).

> **Scope & Framework Tables Note:** All 12 domain/authentication tables are included below. Django also generates many-to-many join tables on `AbstractUser` (`accounts_user_groups`, `accounts_user_user_permissions`) and standard Django framework tables (`django_migrations`, `django_content_type`, `django_session`, `django_admin_log`, `auth_group`, `auth_permission`, `auth_group_permissions`), which are not part of the application domain schema and are omitted from the ERD.

---

## 1. Entity Relationship Diagram (ERD)

![Entity Relationship Diagram](diagrams/erd_diagram.png)

*Figure 4. Project 5 Entity Relationship Diagram (`12` relational PostgreSQL tables).*

### Cardinality & Referential Integrity Summary

- `accounts_user` **1 : 1** `accounts_profile` (`ON DELETE CASCADE`; auto-created via `accounts/signals.py`).
- `accounts_user` **1 : 0..1** `authtoken_token` (`ON DELETE CASCADE`; issued on login/register, deleted on logout).
- `accounts_user` (student) **1 : N** `records_documentrequest` (`student_id`, `ON DELETE PROTECT`).
- `accounts_user` (staff) **0..1 : N** `records_documentrequest` (`assigned_to_id`, `ON DELETE SET NULL`).
- `catalog_documenttype` **1 : N** `catalog_documentrequirement` (`document_type_id`, `ON DELETE CASCADE`, `UNIQUE (document_type_id, name)`).
- `catalog_documenttype` **1 : N** `records_documentrequest` (`document_type_id`, `ON DELETE PROTECT`).
- `records_documentrequest` **1 : N** `records_requestattachment` (`ON DELETE CASCADE`), **0..1 : N** from `catalog_documentrequirement` (`ON DELETE SET NULL`).
- `records_documentrequest` **1 : N** `records_requesthistory` (`ON DELETE CASCADE`).
- `records_documentrequest` **1 : N** `records_staffassignment` (`ON DELETE CASCADE`), guarded by partial unique index `one_active_assignment_per_request` (`WHERE is_active = true`).
- `records_documentrequest` **1 : N** `records_requestrequirementcheck` (`ON DELETE CASCADE`) and `catalog_documentrequirement` **1 : N** `records_requestrequirementcheck` (`ON DELETE CASCADE`), `UNIQUE (request_id, requirement_id)`.
- `records_documentrequest` **1 : 0..1** `records_releaserecord` (`ON DELETE PROTECT`; `ReleaseRecord.delete()` also raises `PermissionDenied`).
- `accounts_user` **1 : N** `notifications_notification` (`ON DELETE CASCADE`); `records_documentrequest` **0..1 : N** `notifications_notification` (`ON DELETE CASCADE`).

---

## 2. Data Dictionary

### Table 1. `accounts_user` (`accounts.User`)
Stores user authentication credentials, personal name, email, and system role (`student`, `staff`, `admin`).

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `username` | `varchar` | `150` | UNIQUE, NOT NULL, LIKE INDEX | Unique login username. |
| `password` | `varchar` | `128` | NOT NULL | PBKDF2-hashed user password. |
| `first_name` | `varchar` | `150` | NOT NULL (`blank=True`) | User's given name. |
| `last_name` | `varchar` | `150` | NOT NULL (`blank=True`) | User's family name. |
| `email` | `varchar` | `254` | NOT NULL (`blank=True`) | User email address. |
| `role` | `varchar` | `20` | NOT NULL, default `'student'` | Role code: `student`, `staff`, or `admin`. |
| `is_active` | `boolean` | — | NOT NULL, default `True` | Controls login permission (`False` = deactivated). |
| `is_staff` | `boolean` | — | NOT NULL, default `False` | Built-in Django flag for `/admin/` access. |
| `is_superuser` | `boolean` | — | NOT NULL, default `False` | Built-in superuser privilege flag (grants admin checks). |
| `date_joined` | `timestamptz` | — | NOT NULL, default `now()` | Account creation timestamp. |
| `last_login` | `timestamptz` | — | NULL | Most recent login timestamp. |

### Table 2. `accounts_profile` (`accounts.Profile`)
Stores role-specific academic/employee identifiers and contact details linked 1:1 with `accounts_user`.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `user_id` | `bigint` | — | FK -> `accounts_user(id)` (`CASCADE`), UNIQUE, NOT NULL | OneToOne link to user account. |
| `student_number` | `varchar` | `30` | UNIQUE, NULL, LIKE INDEX | Student ID number; validated required for `student` accounts. |
| `employee_id` | `varchar` | `30` | UNIQUE, NULL, LIKE INDEX | Employee ID; validated required for `staff` accounts. |
| `middle_name` | `varchar` | `150` | NOT NULL (`blank=True`) | Optional middle name (used in `get_full_name()`; omitted from Flutter Profile & StaffForm). |
| `course` | `varchar` | `150` | NOT NULL (`blank=True`) | Student academic program (e.g., `BS Information Technology`). |
| `year_level` | `varchar` | `20` | NOT NULL (`blank=True`) | `1st_year`, `2nd_year`, `3rd_year`, `4th_year`, `5th_year`, or `graduate`. |
| `contact_number` | `varchar` | `30` | NOT NULL (`blank=True`) | Contact phone number. |
| `address` | `text` | — | NOT NULL (`blank=True`) | Mailing/residential address. |
| `photo` | `varchar` | `100` | NOT NULL (`blank=True`) | Relative path under `media/profiles/` (no UI upload control yet). |
| `created_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Profile creation timestamp. |
| `updated_at` | `timestamptz` | — | NOT NULL (`auto_now`) | Last profile update timestamp. |

### Table 3. `authtoken_token` (`rest_framework.authtoken.Token`)
Stores DRF authentication bearer tokens issued to Flutter/API users.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `key` | `varchar` | `40` | PK, UNIQUE, NOT NULL | 40-character hexadecimal token (`Token <key>`). |
| `user_id` | `bigint` | — | FK -> `accounts_user(id)` (`CASCADE`), UNIQUE, NOT NULL | User owning the token. |
| `created` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Token issuance timestamp. |

### Table 4. `catalog_documenttype` (`catalog.DocumentType`)
Defines requestable academic document types (`COE`, `COG`, `TOR`, etc.).

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `code` | `varchar` | `50` | UNIQUE, NOT NULL, LIKE INDEX | Unique document code slug (e.g., `coe`, `cog`, `tor`). |
| `name` | `varchar` | `150` | NOT NULL | Display name (e.g., `Transcript of Records`). |
| `description` | `text` | — | NOT NULL | Summary description of the document. |
| `guidelines` | `text` | — | NOT NULL | Submission rules shown to students before requesting. |
| `processing_days` | `smallint` | — | NOT NULL, `CHECK (>= 0)`, default `3` | Estimated working days (omitted from Valex `DocumentTypeForm`). |
| `fee` | `numeric` | `(10, 2)` | NOT NULL, default `0.00` | Legacy schema column from migration `0002`; billing/payments are out of scope and unused in UI. |
| `is_active` | `boolean` | — | NOT NULL, default `True` | Controls whether students can select and request this type. |
| `created_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Record creation timestamp. |
| `updated_at` | `timestamptz` | — | NOT NULL (`auto_now`) | Record update timestamp. |

### Table 5. `catalog_documentrequirement` (`catalog.DocumentRequirement`)
Defines required or optional uploaded file rules per document type.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `document_type_id` | `bigint` | — | FK -> `catalog_documenttype(id)` (`CASCADE`), INDEX, NOT NULL, UNIQUE w/ `name` | Parent document type. |
| `name` | `varchar` | `150` | NOT NULL, UNIQUE w/ `document_type_id` | Requirement title (`unique_requirement_per_document_type`). |
| `description` | `text` | — | NOT NULL (`blank=True`) | Instructions shown on upload/checklist cards. |
| `is_mandatory` | `boolean` | — | NOT NULL, default `True` | Marks requirement as mandatory (`True`) or optional (`False`). |
| `allowed_extensions` | `varchar` | `100` | NOT NULL, default `'pdf,jpg,jpeg,png'` | Comma-separated allowed file extensions (no dots; API/Admin editable). |
| `max_file_size_mb` | `smallint` | — | NOT NULL, `CHECK (>= 0)`, default `5` | Maximum file size in MB (API/Admin editable). |
| `display_order` | `smallint` | — | NOT NULL, `CHECK (>= 0)`, default `1` | Sort order within document type (API/Admin editable). |
| `created_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Creation timestamp. |
| `updated_at` | `timestamptz` | — | NOT NULL (`auto_now`) | Update timestamp. |

### Table 6. `records_documentrequest` (`records.DocumentRequest`)
Central transactional entity representing each student academic document request.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `request_number` | `varchar` | `20` | UNIQUE, NOT NULL, INDEX | Server-generated tracking code `REQ-YYYY-NNNNN`. |
| `student_id` | `bigint` | — | FK -> `accounts_user(id)` (`PROTECT`), INDEX, NOT NULL | Owning student account. |
| `document_type_id` | `bigint` | — | FK -> `catalog_documenttype(id)` (`PROTECT`), INDEX, NOT NULL | Requested document type. |
| `assigned_to_id` | `bigint` | — | FK -> `accounts_user(id)` (`SET NULL`), INDEX, NULL | Currently assigned Records Personnel (`staff`). |
| `copies` | `smallint` | — | NOT NULL, `CHECK (copies >= 1)` | Number of requested copies (`copies_gte_1`). |
| `purpose` | `text` | — | NOT NULL | Student-stated purpose of the request. |
| `status` | `varchar` | `30` | NOT NULL, INDEX (also idx w/ `submitted_at`), default `'submitted'` | `submitted`, `under_verification`, `for_processing`, `ready_for_release`, `released`, or `rejected`. |
| `awaiting_student_correction` | `boolean` | — | NOT NULL, default `False` | `True` when returned to student (`submitted`) pending corrected upload/resubmission. |
| `review_notes` | `text` | — | NOT NULL (`blank=True`) | Latest verification, correction, processing, or release instruction note. |
| `rejection_reason` | `text` | — | NOT NULL (`blank=True`) | Mandatory explanation when `status = 'rejected'`. |
| `submitted_at` | `timestamptz` | — | NOT NULL (composite idx w/ `status`) | Initial submission timestamp. |
| `verified_at` | `timestamptz` | — | NULL | Timestamp when verification started. |
| `processed_at` | `timestamptz` | — | NULL | Timestamp when approved to `for_processing`. |
| `ready_at` | `timestamptz` | — | NULL | Timestamp when marked `ready_for_release`. |
| `released_at` | `timestamptz` | — | NULL | Timestamp when `ReleaseRecord` completed release. |
| `rejected_at` | `timestamptz` | — | NULL | Timestamp when marked `rejected`. |
| `created_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Row creation timestamp. |
| `updated_at` | `timestamptz` | — | NOT NULL (`auto_now`) | Last row modification timestamp. |

### Table 7. `records_requestattachment` (`records.RequestAttachment`)
Stores metadata for supporting files uploaded by students under `media/attachments/<request_number>/`.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `request_id` | `bigint` | — | FK -> `records_documentrequest(id)` (`CASCADE`), INDEX, NOT NULL | Parent document request. |
| `requirement_id` | `bigint` | — | FK -> `catalog_documentrequirement(id)` (`SET NULL`), INDEX, NULL | Target requirement (`NULL` for optional extra attachments). |
| `file` | `varchar` | `100` | NOT NULL | Relative `FileField` path inside `MEDIA_ROOT`. |
| `original_name` | `varchar` | `255` | NOT NULL | Original uploaded client filename. |
| `file_size` | `integer` | — | NOT NULL, `CHECK (>= 0)` | File size in bytes. |
| `uploaded_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Upload timestamp (default ordering `-uploaded_at`). |

### Table 8. `records_requesthistory` (`records.RequestHistory`)
Append-only audit trail recording every submission, assignment, check, correction, status change, and release.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `request_id` | `bigint` | — | FK -> `records_documentrequest(id)` (`CASCADE`), INDEX, NOT NULL | Parent document request. |
| `performed_by_id` | `bigint` | — | FK -> `accounts_user(id)` (`SET NULL`), INDEX, NULL | User who performed the action. |
| `from_status` | `varchar` | `30` | NOT NULL (`blank=True`) | Prior workflow status (empty on initial submission). |
| `to_status` | `varchar` | `30` | NOT NULL | Resulting workflow status after the event. |
| `notes` | `text` | — | NOT NULL (`blank=True`) | Remarks, assignment note, or transition explanation. |
| `created_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Chronological event timestamp (default ordering `created_at`). |

### Table 9. `records_staffassignment` (`records.StaffAssignment`)
Logs routing assignments from Administrator to Records Personnel.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `request_id` | `bigint` | — | FK -> `records_documentrequest(id)` (`CASCADE`), INDEX, NOT NULL, Partial UNIQUE (`WHERE is_active`) | Target request (`one_active_assignment_per_request`). |
| `staff_id` | `bigint` | — | FK -> `accounts_user(id)` (`PROTECT`), INDEX, NOT NULL | Assigned Records Personnel (`staff`). |
| `assigned_by_id` | `bigint` | — | FK -> `accounts_user(id)` (`SET NULL`), INDEX, NULL | Administrator who performed assignment. |
| `notes` | `text` | — | NOT NULL (`blank=True`) | Optional triage routing instructions. |
| `is_active` | `boolean` | — | NOT NULL, default `True` | Marks current active assignment (`False` on prior reassignments). |
| `assigned_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Assignment timestamp. |

### Table 10. `records_requestrequirementcheck` (`records.RequestRequirementCheck`)
Tracks Valex Web Office verification status (`Complete` / `Incomplete`) per requirement on a request.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `request_id` | `bigint` | — | FK -> `records_documentrequest(id)` (`CASCADE`), INDEX, NOT NULL, UNIQUE w/ `requirement_id` | Parent request (`unique_requirement_check_per_request`). |
| `requirement_id` | `bigint` | — | FK -> `catalog_documentrequirement(id)` (`CASCADE`), INDEX, NOT NULL | Evaluated document requirement. |
| `checked_by_id` | `bigint` | — | FK -> `accounts_user(id)` (`SET NULL`), INDEX, NULL | Records Personnel who recorded the check. |
| `is_complete` | `boolean` | — | NOT NULL, default `False` | `True` = Complete, `False` = Incomplete. |
| `remarks` | `text` | — | NOT NULL (`blank=True`) | Required when marked incomplete; cleared when complete. |
| `checked_at` | `timestamptz` | — | NOT NULL (`auto_now`) | Timestamp of latest check update. |

### Table 11. `records_releaserecord` (`records.ReleaseRecord`)
Permanent, non-deletable release transaction log (`delete()` raises `PermissionDenied`).

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `request_id` | `bigint` | — | FK -> `records_documentrequest(id)` (`PROTECT`), UNIQUE, NOT NULL | OneToOne link to `released` request. |
| `released_by_id` | `bigint` | — | FK -> `accounts_user(id)` (`SET NULL`), INDEX, NULL | Records Personnel who released the document. |
| `recipient_name` | `varchar` | `150` | NOT NULL | Claimant's full name (student or representative). |
| `delivery_method` | `varchar` | `40` | NOT NULL, default `'campus_pickup'` | `campus_pickup`, `authorized_representative`, or `courier`. |
| `notes` | `text` | — | NOT NULL (`blank=True`) | Optional release confirmation remarks. |
| `released_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Immutable release completion timestamp. |

### Table 12. `notifications_notification` (`notifications.Notification`)
In-app notification feed generated synchronously for request lifecycle events.

| Field | Data Type | Length | Constraints | Description |
| --- | --- | --- | --- | --- |
| `id` | `bigint` | — | PK, `IDENTITY`, NOT NULL | Auto-increment primary key. |
| `user_id` | `bigint` | — | FK -> `accounts_user(id)` (`CASCADE`), INDEX (also composite idx w/ `is_read`), NOT NULL | Recipient user account. |
| `request_id` | `bigint` | — | FK -> `records_documentrequest(id)` (`CASCADE`), INDEX, NULL | Linked document request. |
| `title` | `varchar` | `150` | NOT NULL | Notification summary title. |
| `message` | `text` | — | NOT NULL | Detailed event message displayed in Flutter. |
| `is_read` | `boolean` | — | NOT NULL, default `False` (composite idx w/ `user_id`) | Whether the recipient has read the notification. |
| `created_at` | `timestamptz` | — | NOT NULL (`auto_now_add`) | Notification creation timestamp (default ordering `-created_at`). |
