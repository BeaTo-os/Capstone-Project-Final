# Use Cases

| ID | Use case | Actor | Main flow | Alternate / exception |
|---|---|---|---|---|
| UC-01 | Sign in | All | Enter credentials, receive session (web) or token (mobile) | Wrong password or inactive account: error shown; expired token: redirected to login |
| UC-02 | Register equipment | Admin, Custodian | Fill form, save, system creates QR | Duplicate asset code/serial rejected; custodian outside assigned location rejected |
| UC-03 | Look up by QR | Any | Scan or type code, equipment detail opens | Unknown code: "not found" |
| UC-04 | Check availability | Borrower | Pick dates and quantity, system returns availability | Maintenance/inactive/insufficient stock reported |
| UC-05 | Reserve equipment | Borrower | Submit form, reservation is Pending, staff notified | Past start, end before start, overlap exceeding stock: rejected |
| UC-06 | Approve reservation | Admin, Custodian | Review, approve (optionally mark ready), borrower notified | Re-checks availability; own request blocked |
| UC-07 | Reject reservation | Admin, Custodian | Enter mandatory reason, borrower notified | Empty reason rejected |
| UC-08 | Cancel reservation | Borrower, staff | Cancel with reason | Non-cancellable status rejected |
| UC-09 | Issue equipment | Custodian, Admin | Choose ready reservation, record condition/accessories/return date | Not-ready reservation rejected; equipment status becomes Borrowed |
| UC-10 | Process return | Custodian, Admin | Record condition, missing items, damage; equipment restocked | Damage moves item to Maintenance; second return rejected |
| UC-11 | Monitor overdue | Custodian, Admin | Overdue list, send reminder | Borrower receives notice |
| UC-12 | View notifications | All | List, mark read | |
| UC-13 | Manage users | Admin | Create, edit, activate/deactivate, assign locations | |
| UC-14 | View reports / export CSV | Admin, Custodian | Filter and export | Custodian data limited to own locations |
| UC-15 | Review audit log, change settings | Admin | | Non-admins blocked |

## Reservation lifecycle
`PENDING -> APPROVED -> READY_FOR_ISSUANCE -> ISSUED -> COMPLETED`; `PENDING -> REJECTED`; cancellable states -> `CANCELLED`.
Borrowing lifecycle: `ACTIVE -> OVERDUE (automatic) -> RETURNED`.
