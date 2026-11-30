# ERD and data dictionary

## Entity-relationship diagram

```mermaid
erDiagram
  User ||--|| Profile : has
  User ||--o{ DocumentRequest : submits
  User ||--o{ DocumentRequest : assigned_to
  DocumentType ||--o{ DocumentRequirement : lists
  DocumentType ||--o{ DocumentRequest : requested_as
  DocumentRequest ||--o{ RequestAttachment : files
  DocumentRequest ||--o{ RequestHistory : history
  DocumentRequest ||--o{ StaffAssignment : assignments
  DocumentRequest ||--o| ReleaseRecord : release
  DocumentRequirement ||--o{ RequestAttachment : for
  User ||--o{ Notification : receives
  DocumentRequest ||--o{ Notification : about

  User {
    int id PK
    string username
    string password
    string role
  }
  Profile {
    int id PK
    int user_id FK
    string student_number
    string employee_id
    string course
    string year_level
  }
  DocumentType {
    int id PK
    string code
    string name
    int processing_days
    bool is_active
  }
  DocumentRequest {
    int id PK
    string request_number
    int student_id FK
    int document_type_id FK
    int copies
    string status
  }
  ReleaseRecord {
    int id PK
    int request_id FK
    string recipient_name
    string delivery_method
    datetime released_at
  }
```

## Data dictionary

### User (`accounts_user`)

| Field | Type | Notes |
| --- | --- | --- |
| id | integer PK | |
| username | varchar(150) unique | Login name |
| password | hash | Django hasher |
| email, first_name, last_name | varchar | |
| role | varchar(20) | `student`, `staff`, `admin` |
| is_active | bool | Disabled accounts cannot log in |

### Profile (`accounts_profile`)

| Field | Type | Notes |
| --- | --- | --- |
| user_id | OneToOne FK | Cascade delete |
| student_number | varchar(30) unique, nullable | Required if role is student |
| employee_id | varchar(30) unique, nullable | Required if role is staff |
| course, year_level, contact_number, address | | Student details |
| photo | image | Optional |

### DocumentType / DocumentRequirement

| Field | Notes |
| --- | --- |
| code | Unique slug, e.g. `coe`, `cog`, `tor` |
| guidelines | Shown before submit |
| processing_days | Typical wait |
| is_active | Hidden from students when false |
| allowed_extensions | e.g. `pdf,jpg,jpeg,png` |
| max_file_size_mb | Default 5 |
| unique (document_type, name) | One requirement name per type |

### DocumentRequest

| Field | Notes |
| --- | --- |
| request_number | `REQ-YYYY-NNNNN`, unique, not edited by users |
| copies | Check constraint ≥ 1 |
| status | Workflow value |
| assigned_to | Nullable FK to staff/admin |
| submitted_at / verified_at / processed_at / ready_at / released_at / rejected_at | Timestamps |
| rejection_reason | Set on reject |

### RequestHistory

from_status, to_status, notes, performed_by, created_at. Ordered by time. Forms the audit trail.

### RequestAttachment

file stored under `media/attachments/<request_number>/`, original_name, file_size, requirement FK, uploaded_at.

### StaffAssignment

staff, assigned_by, notes, is_active. At most one active assignment per request.

### ReleaseRecord

One-to-one with request. recipient_name, delivery_method (`campus_pickup`, `authorized_representative`, `courier`), released_by, released_at.

### Notification

user, optional request, title, message, is_read, created_at.
