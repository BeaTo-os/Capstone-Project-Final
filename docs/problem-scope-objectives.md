# Problem, scope, and objectives

## Problem

Students still request certificates of enrollment, certificates of grades, and transcripts of records through paper forms or informal messages. The Records Office cannot easily see which requests are incomplete, who is processing them, or when a document was released. Students also have no reliable way to track status.

## Goal

Build one system where a student submits a request on a phone, the Records Office processes it in a web office, and both sides see the same PostgreSQL record through authenticated APIs.

## In scope

- Student registration, login, and profile
- Catalog of document types, guidelines, and attachment requirements
- Request submission with copies, purpose, unique request number, and file uploads
- Staff verification (accept / reject with reason)
- Controlled workflow with timestamps and actor history
- Assignment of a request to records personnel
- Release recording (date, recipient, delivery method)
- In-app notifications
- Valex web dashboard and processing reports
- Flutter student and staff screens that call live DRF endpoints

## Out of scope

- Generating or editing the official TOR/COE PDF itself
- Payment / cashier integration
- SMS or email gateways (console/in-app only in this build)
- Project 2 equipment inventory and the other capstone briefs

## Objectives

1. Digitize academic document requests and track processing.
2. Provide DRF endpoints for submission, validation, and status updates.
3. Give students a Flutter interface for catalog, requests, attachments, and tracking.
4. Enforce verification, processing, assignment, and release on the server.
5. Report pending queues, volume, completion, and turnaround.

## Success measure

A student creates a request in Flutter; it is stored in PostgreSQL; staff process it in the Valex office; the student sees the new status and release instructions in Flutter.
