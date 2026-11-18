# Capstone manuscript draft — Project 5

Use this as the body for the printed manuscript. Replace the student group name and add screenshots from your live demo.

## 1. Introduction

Universities issue enrollment certificates, grade certificates, and transcripts through a records office. Paper queues hide incomplete requirements and make it hard for a student to know whether a request is being verified, printed, or ready for pickup. This project implements an electronic request, processing, and release system. The official document itself is still produced outside the system; the software tracks the request.

## 2. Objectives

1. Digitize requests and track processing.
2. Expose submission, validation, and status updates through DRF.
3. Provide a Flutter student interface for catalog, attachments, and tracking.
4. Enforce verification, assignment, processing, and release.
5. Report queues, volume, and turnaround.

## 3. Scope and limitations

In scope: three roles, catalog, requests, uploads, workflow, assignment, notifications, Valex office, reports, Flutter student/staff apps, Swagger, PostgreSQL.  
Out of scope: official TOR generation, payments, SMS, and the other four capstone briefs.

## 4. Design

Clients are Flutter and the Valex office. Both talk to one Django project. Flutter uses Token Auth; the office uses sessions. PostgreSQL stores users, catalog, requests, history, assignments, releases, and notifications. Workflow transitions are validated in `records/workflow.py` so the API and the website cannot skip steps.

See `architecture.md` and `erd-and-data-dictionary.md`.

## 5. Implementation

- `accounts` — custom User.role, Profile, register/login
- `catalog` — document types and requirements
- `records` — request number generator, attachments, history, release
- `notifications` — in-app messages on each important event
- `office` — Valex templates for dashboard, queues, reports, admin catalog
- `mobile` — Provider + http client, student catalog/request/track screens, staff queue actions

Seeded types: Certificate of Enrollment (`coe`), Certificate of Grades (`cog`), Transcript of Records (`tor`).

## 6. Testing

Thirty-three Django tests cover permissions, workflow, uploads, office actions, and a token-based student/staff cycle. Flutter analyzer is clean. Chrome was used to exercise the UI against the live API. The mandatory Android APK demonstration remains pending Android Studio.

## 7. Conclusions

The functional core of Project 5 runs locally: a student request persists in PostgreSQL, staff process it in Valex, and Flutter reads the same record. Completing Git history (this repository), the Android APK, and a hosted demo will close the remaining submission items.

## 8. References

Capstone Projects Finals brief, *Five Software Development Capstone Project Briefs*, Project 5. Django, DRF, Flutter, PostgreSQL, and Valex documentation.
