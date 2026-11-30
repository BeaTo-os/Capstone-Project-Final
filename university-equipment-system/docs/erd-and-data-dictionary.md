# ERD and Data Dictionary

## Entity-relationship diagram

```mermaid
erDiagram
    USER ||--o{ RESERVATION : "borrower"
    USER ||--o{ RESERVATION : "reviewer"
    USER ||--o{ BORROWING : "borrower"
    USER ||--o{ BORROWING : "issuing_custodian"
    USER }o--o{ LOCATION : "assigned_locations"
    USER ||--o{ NOTIFICATION : "recipient"
    USER ||--o{ AUDIT_LOG : "actor"
    CATEGORY ||--o{ EQUIPMENT : "classifies"
    LOCATION ||--o{ EQUIPMENT : "houses"
    EQUIPMENT ||--o{ RESERVATION : "reserved in"
    EQUIPMENT ||--o{ BORROWING : "borrowed in"
    RESERVATION ||--o| BORROWING : "issued as"
    NOTIFICATION }o--o| RESERVATION : "about"
    NOTIFICATION }o--o| BORROWING : "about"
    NOTIFICATION }o--o| EQUIPMENT : "about"
```

## Tables (app label in parentheses)

### User (`accounts`) - extends Django `AbstractUser`
| Field | Type | Notes |
|---|---|---|
| username, password, first_name, last_name, email, is_active | Django defaults | password hashed |
| role | char | `ADMINISTRATOR`, `CUSTODIAN`, `BORROWER` |
| university_id | char, unique, nullable | Student/employee ID |
| department, phone_number | char | |
| assigned_locations | M2M Location | Custodian scope |
| created_at, updated_at | datetime | |

### Category (`inventory`)
`name` (unique), `code` (unique), `description`, `is_active`, `created_at`, `updated_at`.

### Location (`inventory`)
`name` (unique), `code` (unique), `building`, `room_number`, `location_type` (`LABORATORY`, `OFFICE`, `STORAGE`, `OTHER`), `description`, `is_active`, timestamps.

### Equipment (`inventory`)
| Field | Type | Notes |
|---|---|---|
| name, brand, model, description | char/text | |
| asset_code | char, unique, indexed | |
| serial_number | char, unique, nullable | |
| category, location | FK (PROTECT) | History is preserved; deactivate instead of delete |
| laboratory_or_office | char | |
| total_quantity, available_quantity | int | Check constraints: total >= 1, 0 <= available <= total |
| condition | char | `EXCELLENT`, `GOOD`, `FAIR`, `DAMAGED`, `UNDER_MAINTENANCE` |
| status | char | `AVAILABLE`, `RESERVED`, `BORROWED`, `UNDER_MAINTENANCE`, `INACTIVE` |
| acquisition_date, acquisition_cost | date / decimal(12,2) | |
| image, qr_code_image | image | `qr_identifier` is an opaque unique token encoded in the QR |
| registered_by, assigned_custodian | FK User | |
| is_active, deactivated_at, deactivated_by, deactivation_reason | | Soft deactivation |

### Reservation (`reservations`)
`reference_number` (unique, `RES-YYYY-NNNNN`), `borrower` FK, `equipment` FK, `quantity`, `submitted_at`,
`requested_start`, `requested_end`, `purpose`, `status` (`PENDING`, `APPROVED`, `REJECTED`, `CANCELLED`,
`READY_FOR_ISSUANCE`, `ISSUED`, `COMPLETED`), `reviewer` FK, `reviewed_at`, `review_remarks`,
`cancelled_by` FK, `cancelled_at`, `cancellation_reason`, `updated_at`.

### BorrowingTransaction (`borrowing`)
`transaction_reference` (unique, `BRW-YYYY-NNNNN`), `reservation` (one-to-one), `borrower`, `equipment`, `quantity`,
`issued_at`, `expected_return_at`, `issuing_custodian`, `condition_before_release`, `accessories_included`,
`release_remarks`, `status` (`ACTIVE`, `OVERDUE`, `RETURNED`), `actual_return_at`, `return_processor`,
`condition_on_return`, `missing_accessories`, `damage_reported`, `damage_notes`, `return_remarks`, `return_photo`,
`overdue_notified_at`, timestamps.

### Notification (`notifications`)
`recipient` FK, `notification_type` (`RESERVATION_SUBMITTED`, `RESERVATION_APPROVED`, `RESERVATION_REJECTED`,
`RESERVATION_CANCELLED`, `READY_FOR_ISSUANCE`, `EQUIPMENT_ISSUED`, `RETURN_REMINDER`, `OVERDUE_NOTICE`,
`EQUIPMENT_RETURNED`), `title`, `message`, optional `related_reservation/borrowing/equipment`, `is_read`, `read_at`, `created_at`.

### AuditLog (`reports`) - append-only
`actor` FK, `action`, `target_model`, `target_id`, `target_label`, `previous_value` (JSON), `new_value` (JSON), `remarks`, `created_at`. Exposed read-only through API/admin.

### SystemSetting (`reports`) - singleton
`institution_name`, `default_max_borrow_days`, `return_reminder_hours_before`, `allow_borrower_qr_scan`,
`require_approval_for_reservations`, `support_email`, `updated_by`, `updated_at`.

## Integrity rules
- Availability for a window = total_quantity minus the sum of quantities of overlapping APPROVED / READY_FOR_ISSUANCE reservations and ACTIVE / OVERDUE borrowings (maintenance and inactive equipment are not available).
- Reservation create/approve/issue run in `transaction.atomic` and lock the equipment row with `select_for_update`, so concurrent requests cannot oversell.
- Foreign keys to equipment, category and location use `PROTECT`.
