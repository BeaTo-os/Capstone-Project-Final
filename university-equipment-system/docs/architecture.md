# Architecture

```mermaid
flowchart LR
    A[Flutter Android app] -- HTTPS/HTTP + Token --> API
    W[Browser: Valex web UI] -- session + CSRF --> V[Django views / templates]
    subgraph Django project backend/
      API[DRF API + drf-spectacular]
      V
      S[Service layer: reservations, borrowing, reports, notifications]
      API --> S
      V --> S
    end
    S --> DB[(PostgreSQL 16)]
    S --> M[(media: photos, QR PNGs)]
```

## Django apps
| App | Responsibility |
|---|---|
| `accounts` | Custom `User`, roles, location scope, auth endpoints, object-level permission querysets, `seed_demo_data` |
| `inventory` | Category, Location, Equipment, QR generation and lookup |
| `reservations` | Reservation model, availability checking, approve/reject/cancel services |
| `borrowing` | BorrowingTransaction, issue/return services, overdue sync, `check_overdue` command |
| `notifications` | Notification model and API |
| `reports` | KPIs, report builder, CSV, AuditLog, SystemSetting |
| `web` | Valex template views (staff pages, borrower portal) |
| `config` | Settings, URLs, DRF exception handler, test utilities |

## Key design decisions
- **Service layer with transactions**: all stock-affecting operations lock the equipment row (`select_for_update`) and run in `transaction.atomic`.
- **Condition and status are separate fields**; availability status is recomputed from active holds.
- **Object-level scoping** in querysets (borrower = own; custodian = assigned locations; admin = all), applied identically in the API and web.
- **Valex**: Tailwind CSS 3.4 + Preline UI assets copied selectively into `backend/static/valex/`; pages extend `templates/base.html` with shared partials (status badge, pagination, sidebar, header).
- **Flutter**: `provider` for state, a single `ApiClient` (token header, 401 handling), `flutter_secure_storage` for the token, `mobile_scanner` for QR.

## Web wireframe map
Login > Dashboard (KPI cards, charts, pending approvals, overdue) > Inventory (list, detail with QR, create/edit, QR lookup) >
Reservations (list, approval queue, detail) > Borrowing (issuance queue, issue form, active, overdue, returns, return form) >
Users (borrowers, custodians, create/detail/edit) > Notifications > Reports > Audit Logs > Settings.

## Mobile screen map
Login > Home shell (bottom navigation): Dashboard, Equipment catalog (detail > Reserve), Reservations (detail > approve/reject/issue/cancel), Borrowings (detail > return), Notifications, Profile (change password, logout); Scanner reachable from the catalog.
