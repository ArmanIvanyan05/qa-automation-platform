# API overview

All product endpoints use `/api/v1`. Register with `POST /auth/register`, log in with `POST /auth/login`, refresh with `/auth/refresh`, and inspect identity at `/auth/me`. Supply `Authorization: Bearer <access-token>`.

Projects support create/list/get/update/delete at `/projects`; list accepts `name`, `page`, and `page_size`. Import specs under `/projects/{id}/specifications/raw` or `/upload`, inspect operations, call `/projects/{id}/generate`, download `/generated-tests.zip`, and create runs at `/runs`. Run reports end in `/report.json` or `/report.html`.

Errors use `{"error":{"code":"...","message":"...","request_id":"..."}}` with appropriate HTTP status codes.
