# Use-case model

## Diagram

```mermaid
flowchart LR
  Student --> UC1[Register and log in]
  Student --> UC2[Update profile]
  Student --> UC3[Browse catalog]
  Student --> UC4[Submit request]
  Student --> UC5[Upload attachments]
  Student --> UC6[Track status and history]
  Student --> UC7[Read notifications]
  Staff --> UC8[Verify accept or reject]
  Staff --> UC9[Assign request]
  Staff --> UC10[Mark ready and record release]
  Staff --> UC11[View dashboard and reports]
  Admin --> UC12[Manage catalog and staff]
  Admin --> UC8
  Admin --> UC10
  Admin --> UC11
```

## Essential use cases

### UC-01 Register and log in (Student)

**Actor:** Student  
**Main flow:** Open Flutter → Create account → receive token → land on catalog.  
**Alt:** Invalid password or duplicate student number → API 400, message shown.

### UC-02 Submit a document request (Student)

**Precondition:** Logged in as student, catalog item is active.  
**Main flow:** Choose type → copies and purpose → submit → system assigns `REQ-YYYY-NNNNN` and status Submitted → upload required files → track.  
**Alt:** Purpose empty → form/API validation error.

### UC-03 Verify requirements (Staff)

**Precondition:** Request is Submitted or Under Verification.  
**Main flow:** Open request in office or Flutter staff actions → accept → status becomes For Processing.  
**Alt:** Reject with reason → Rejected; student is notified.

### UC-04 Process and release (Staff)

**Main flow:** For Processing → Ready for Release → enter recipient and delivery method → Released.  
**Alt:** Skip from Submitted to Released → blocked.

### UC-05 Assign personnel (Staff/Admin)

**Main flow:** Choose staff member → assignment row stored, `assigned_to` updated, both staff and student notified.

### UC-06 Administer catalog (Admin)

**Main flow:** Create/edit document type and requirements in Valex. Inactive types are hidden from students.

### UC-07 View reports (Staff/Admin)

**Main flow:** Open Reports / `/api/reports/summary/` → pending queue, counts by status, released this month, average turnaround hours.
