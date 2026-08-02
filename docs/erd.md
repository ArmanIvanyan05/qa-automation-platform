# Entity relationship diagram

```mermaid
erDiagram
  USER ||--o{ PROJECT : owns
  PROJECT ||--o{ API_SPECIFICATION : contains
  API_SPECIFICATION ||--o{ API_OPERATION : discovers
  PROJECT ||--o{ GENERATED_TEST : generates
  API_OPERATION ||--o{ GENERATED_TEST : source
  PROJECT ||--o{ TEST_RUN : executes
  TEST_RUN ||--o{ TEST_RESULT : contains
  GENERATED_TEST ||--o{ TEST_RESULT : records
```
