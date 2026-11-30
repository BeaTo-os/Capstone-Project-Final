# Problem, Scope, and Objectives

## Problem statement
University laboratories and offices track equipment on paper or spreadsheets. This causes double-booked items, unclear
custody, unreturned or late items, undocumented damage, and no reliable history for audits or planning.

## General objective
Provide a role-based system that manages the full equipment lifecycle: registration with QR identification, reservation,
approval, issuance, return, overdue monitoring, notification, reporting and auditing.

## Specific objectives
1. Maintain an equipment registry with category, location, condition, status and a unique printable QR code.
2. Let borrowers browse, check availability of and reserve equipment from an Android app.
3. Prevent double-booking by checking overlapping approved/held reservations and active borrowings against stock, transactionally.
4. Let custodians approve or reject reservations (with reasons), issue equipment and record condition on release and return.
5. Detect overdue items automatically and notify borrowers and staff.
6. Give administrators dashboards, filterable reports with CSV export, an immutable audit log and user/system management.

## Scope (in)
Django web administration (Valex UI), DRF API with OpenAPI docs, PostgreSQL storage, Flutter Android client, in-app notifications, QR generation and scanning, role and location-based permissions.

## Out of scope
Email/SMS/push delivery, payments/fines, barcode hardware integration, iOS build, offline mode, multi-institution tenancy, procurement and depreciation accounting.

## Assumptions
Users have university accounts created by an administrator; the server is reachable on the campus network; equipment is physically issued by a custodian.
