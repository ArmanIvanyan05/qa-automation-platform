# Request flows

```mermaid
sequenceDiagram
  actor QA
  participant API
  participant Parser
  participant DB
  QA->>API: Upload OpenAPI document
  API->>Parser: Safe parse and validate
  Parser-->>API: Canonical checksum and operations
  API->>DB: Persist spec and operations transactionally
  API-->>QA: Import summary
```

```mermaid
sequenceDiagram
  actor QA
  participant API
  participant Guard as Target guard
  participant Runner
  participant DB
  QA->>API: Create run
  API->>Guard: Validate configured HTTP(S) target
  API->>DB: pending run
  API->>Runner: Background safe checks
  Runner->>DB: results and completed totals
```
