# System architecture

## Context

```mermaid
flowchart TB
  subgraph clients [Clients]
    Flutter["Flutter app<br/>Student and staff"]
    Valex["Valex web office<br/>Staff and admin"]
  end
  subgraph server [Django host]
    DRF["DRF Token API /api/"]
    Office["Django templates /"]
    Swagger["Swagger /api/docs/"]
  end
  PG[(PostgreSQL 16 :5433)]
  Files[Media files /media/]

  Flutter -->|JSON + Token| DRF
  Valex -->|Session cookie| Office
  DRF --> PG
  Office --> PG
  DRF --> Files
  Swagger --> DRF
```

## Django applications

| App | Responsibility |
| --- | --- |
| `config` | Settings, URLs, exception handler |
| `accounts` | User, Profile, register/login/token, permissions |
| `catalog` | DocumentType, DocumentRequirement |
| `records` | Request, attachments, history, assignment, release, workflow |
| `notifications` | In-app messages |
| `office` | Valex pages and forms |

## Security

- DRF `TokenAuthentication` for Flutter
- Session authentication for the office
- Object permission: students may only read their own requests
- Workflow changes only from staff/admin
- File type and size checked on the server, not only in the app
- `.env` holds secrets and is not committed

## Status workflow (server-enforced)

```mermaid
stateDiagram-v2
  [*] --> Submitted
  Submitted --> UnderVerification
  Submitted --> Rejected
  UnderVerification --> ForProcessing
  UnderVerification --> Rejected
  ForProcessing --> ReadyForRelease
  ForProcessing --> Rejected
  ReadyForRelease --> Released
  Released --> [*]
  Rejected --> [*]
```
