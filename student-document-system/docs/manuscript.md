# Capstone Documentation Summary — Project 5

**Project Title:** Student Document Request, Processing, and Release Management System  
**Consolidated Deliverable:** Also compiled in [`../../docs/Project5.docx`](../../docs/Project5.docx) following the capstone reference template structure (`Scope`, `Problem Statement`, `Objectives & Measures`, `Use Case Diagram`, `Essential Use-Case Tables`, `API Documentation`, `System Architecture`, `ERD`, `Data Dictionary`, and `Verification & Implementation Notes`).

---

## 1. Introduction

Project 5 is a system for the electronic submission, processing, and release tracking of requests for academic documents, such as certificates of enrollment, certificates of grades, and transcripts of records. Students use Flutter to submit and monitor requests. Records office personnel use the Django web interface to verify submitted requirements, process requests, and record release transactions. The scope is request management, not the generation or modification of official academic records.

## 2. Scope, Problem Statement, and Objectives

See [Scope, Problem Statement, and Objectives of the Project](problem-scope-objectives.md) for the scope, problem statement, general objective, specific objectives (`1–5`), and measures in Table 1. These sections follow the Project 5 section of the capstone brief.

## 3. Use Cases and Interface Wireframes

- **Use-Case Model (`UC-01`–`UC-16`):** Documented with rendered diagram (`diagrams/use_case_diagram.png`) and 2-column Essential Use-Case Description Tables in [Use-Case Model](use-cases.md).
- **UI & Client Flow:** Documented for both Flutter mobile screens (`13` active screens + `3` noted unused legacy screens) and Valex web templates in [Interface Wireframes](wireframes.md).

## 4. System Architecture and Database Design

- **Architecture & Workflow:** Layered architecture diagram (`diagrams/system_architecture_diagram.png`), communication protocols, module table, and state machine (`diagrams/workflow_state_diagram.png`) are documented in [System Architecture Diagram](architecture.md).
- **Database Schema (`12` Tables):** Crow's-foot ERD (`diagrams/erd_diagram.png`) and PostgreSQL-verified Data Dictionary tables (`Field | Data Type | Length | Constraints | Description`) are documented in [ERD and Data Dictionary](erd-and-data-dictionary.md).
- **API & Web Routes:** Summary endpoint tables, payload specifications, error handling, Valex web routes, and verified API-vs-Valex differences are documented in [API Endpoint Documentation](api.md).

## 5. Software Requirements, Verification, and Demonstration

- **SRS & Known Implementation Nuances:** Documented in [Software Requirements Specification](srs.md) (explicitly recording minor schema/UI differences such as unused `fee` and `photo` columns, `middle_name` UI omissions, `RequestRequirementCheck` Valex-only enforcement, `courier` UI omission, and non-web `open_link_stub.dart` behavior).
- **Automated Verification:** `manage.py check` (`0` issues), `manage.py test` (`57/57` passing), `flutter analyze` (`0` issues), and `flutter test` (`5/5` passing) are recorded in [End-to-End Testing Results](test-results.md).
- **Setup & Demo Walkthrough:** Documented in [Installation, APK, and Local Setup Guide](installation-and-apk.md) and [Representative Sample Records and End-to-End Demonstration Guide](sample-records-and-demo-guide.md).
