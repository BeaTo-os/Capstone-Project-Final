# Scope, Problem Statement, and Objectives of the Project

**Project:** Project 5 — Student Document Request, Processing, and Release Management System  
**Content source:** Project 5 section of the capstone project brief

---

## Scope

The Student Document Request, Processing, and Release Management System covers the electronic submission, processing, and release tracking of requests for academic documents, such as certificates of enrollment, certificates of grades, and transcripts of records. The roles are student, records personnel, and administrator. Students use Flutter to sign in, view document requirements, submit requests and supporting attachments, track their status, and see release instructions. Records office personnel use the Django web interface to verify submitted requirements, process requests, and record release transactions. Authorized records personnel may also review and update assigned requests through mobile views.

A request includes the document type, the number of copies, the purpose, and the supporting attachments. Each request receives a unique request number and a submission timestamp. The document catalog provides the available document types, their requirements, and their guidelines. Verification reviews the completeness of a request and accepts or rejects a deficient request. The processing workflow is Submitted, Under Verification, For Processing, Ready for Release, and Released, together with a rejection pathway. Requests are routed to authorized personnel. Tracking retains the status, history, timestamps, and staff action records. In-app notifications report status changes and release availability. A release record stores the release date, the recipient, and the delivery method. The dashboard and reports present pending queues, request volume, completion, and turnaround. The scope is request management, not the generation or modification of official academic records.

## Problem Statement

The project addresses the need for electronic submission, processing, and release tracking of requests for academic documents, such as certificates of enrollment, certificates of grades, and transcripts of records. Students need to submit and monitor these requests. Records office personnel need to verify the submitted requirements, process the requests, and record the release transactions. The study covers request management and does not cover the generation or modification of official academic records.

Specifically, the study seeks to answer the following problems:

1. How can academic document requests be digitized and their processing tracked?
2. How can request submission, validation, and status updates be provided through DRF endpoints?
3. How can a Flutter student interface support requests, attachments, and status tracking?
4. How can verification, processing, staff assignment, and release follow a controlled workflow?
5. How can processing-time and document request statistics be generated?

## Objectives of the Project

### General Objective

The general objective is to develop a Student Document Request, Processing, and Release Management System for the electronic submission, processing, and release tracking of requests for academic documents, such as certificates of enrollment, certificates of grades, and transcripts of records. Students use Flutter to submit and monitor requests, and records office personnel use the Django web interface to verify submitted requirements, process requests, and record release transactions.

### Specific Objectives

The project aims to achieve the following objectives:

1. To digitize academic document requests and track their processing.
2. To provide DRF endpoints for request submission, validation, and status updates.
3. To develop a Flutter student interface for requests, attachments, and status tracking.
4. To implement controlled verification, processing, staff assignment, and release workflows.
5. To generate processing-time and document request statistics.

### Table 1. Measures for the Specific Objectives

Table 1 shows how each objective will be measured. The measure is the evidence for the corresponding item in the Project 5 completion checklist.

| No. | Specific objective | Evidence from the Project 5 checklist |
| --- | --- | --- |
| 1 | Digitize academic document requests and track their processing. | Document request creation; unique request number assignment; student tracking and notifications; authorized workflow transitions. |
| 2 | Provide DRF endpoints for request submission, validation, and status updates. | API validation, permission, and integration tests; document request creation; file attachment validation and upload. |
| 3 | Develop a Flutter student interface for requests, attachments, and status tracking. | Flutter student and staff workflows; student profile and document catalog; file attachment validation and upload; student tracking and notifications. |
| 4 | Implement controlled verification, processing, staff assignment, and release workflows. | Authentication and role-based permission controls; completeness verification; authorized workflow transitions; staff assignment and history log; document release transaction recording. |
| 5 | Generate processing-time and document request statistics. | Staff dashboard and processing reports. |
