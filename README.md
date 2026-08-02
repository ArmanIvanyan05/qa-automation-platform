# API Quality Control Platform

A production-oriented FastAPI application for importing OpenAPI 3 specifications, generating deterministic HTTPX/pytest contract tests, executing safe read-only checks, and retaining quality reports.

## Features

- JWT registration/login/refresh with Argon2 password hashing and role/ownership enforcement
- OpenAPI 3 JSON/YAML validation and operation discovery
- Deterministic contract-test generation with manual review for mutating operations
- SSRF-resistant target validation, controlled execution, run history, statistics, and JSON/HTML exports
- Server-rendered dashboard with no external assets
- PostgreSQL production storage, isolated SQLite tests, Alembic, Docker, and CI

## Quick start (Windows PowerShell)

```powershell
Copy-Item .env.example .env
.\scripts\bootstrap.ps1
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Linux/macOS users can run `cp .env.example .env && ./scripts/bootstrap.sh`. API docs are at `http://127.0.0.1:8000/docs`.

## Docker

```text
docker compose up --build
```

The Compose stack runs PostgreSQL migrations before starting the non-root API container. Replace all example secrets before non-local deployment.

## Configuration

All settings use the `AQC_` prefix. See `.env.example`. Private/local target access is disabled by default and should only be enabled for controlled development.

| Variable | Purpose | Default |
|---|---|---|
| `AQC_SECRET_KEY` | HS256 signing secret (32+ characters) | unsafe development value; rejected in production |
| `AQC_DATABASE_URL` | SQLAlchemy database URL | local SQLite |
| `AQC_ENVIRONMENT` | `development` or `production` behavior | `development` |
| `AQC_CORS_ORIGINS` | JSON array of allowed browser origins | `[]` |
| `AQC_ALLOW_PRIVATE_TARGETS` | controlled local-testing override | `false` |
| `AQC_MAX_UPLOAD_BYTES` | OpenAPI upload limit | 2 MiB |
| `AQC_EXECUTION_TIMEOUT_SECONDS` | generated pytest subprocess timeout | 30 seconds |
| `AQC_RESPONSE_TIME_LIMIT_MS` | generated response-time assertion | 3000 ms |

## Database migrations

Run `alembic upgrade head`; inspect with `alembic current`.

## API workflow

Register at `POST /api/v1/auth/register`, log in at `/api/v1/auth/login`, then use the bearer access token to create a project, import a spec, generate tests, and create a run. See [API overview](docs/api-overview.md).

```bash
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"qa@example.com","password":"replace-with-a-strong-password"}'

curl -X POST http://127.0.0.1:8000/api/v1/projects \
  -H "Authorization: Bearer $ACCESS_TOKEN" -H 'Content-Type: application/json' \
  -d '{"name":"Pet API","base_url":"https://api.example.com"}'
```

Import `examples/sample-openapi.yaml` as multipart form data or send its text to the raw endpoint. Generate and download deterministic tests:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/projects/1/specifications/upload \
  -H "Authorization: Bearer $ACCESS_TOKEN" -F file=@examples/sample-openapi.yaml
curl -X POST http://127.0.0.1:8000/api/v1/projects/1/generate \
  -H "Authorization: Bearer $ACCESS_TOKEN"
curl -OJ http://127.0.0.1:8000/api/v1/projects/1/generated-tests.zip \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

Safe GET/HEAD/OPTIONS tests can be run and reported; mutation and unresolved-path tests remain manual-review-only:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/projects/1/runs \
  -H "Authorization: Bearer $ACCESS_TOKEN" -H 'Content-Type: application/json' \
  -d '{"environment_name":"staging","target_base_url":"https://api.example.com"}'
curl http://127.0.0.1:8000/api/v1/projects/1/runs/1/report.json \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

## Quality checks

```text
ruff format --check .
ruff check .
mypy app
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

## Architecture and documentation

The layered layout separates routes, schemas, services, persistence models, and infrastructure. Detailed documentation is under `docs/`, including architecture, security, testing, ERD, request flows, and ADRs.

```text
app/
  api/routes/       HTTP endpoints and dependencies
  core/             settings, security, errors, logging
  db/               engine and transaction-scoped sessions
  models/           SQLAlchemy domain entities
  schemas/          Pydantic public contracts
  services/         parsing, generation, execution, reports
  templates/static/ server-rendered UI and local CSS
alembic/             schema migrations
tests/unit/          isolated domain/security tests
tests/integration/   in-process API workflows
docs/                architecture, security, testing, diagrams, ADRs
scripts/             Windows and POSIX bootstrap/check helpers
```

## Screenshots

Dashboard screenshots are not committed because browser capture is environment-specific. Run the application locally to view the server-rendered dashboard.

## Troubleshooting

- Readiness fails: verify the database URL and migration state.
- Target rejected: public HTTP(S) destinations are required unless the documented development override is enabled.
- Docker startup fails: confirm the Docker daemon is running and ports 8000/5432 are free.

## Security and limitations

Version 1 background work is process-local and is not a distributed job queue. Generated checks intentionally avoid destructive requests and do not invent credentials or payloads. Review [security guidance](docs/security.md) before deployment.

## Roadmap

- Durable external job runner
- Explicit team/project sharing
- Signed report artifacts and richer response-schema assertions

## License

MIT License. See `LICENSE`.
