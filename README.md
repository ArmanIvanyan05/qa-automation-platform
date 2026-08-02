# API Quality Control Platform

[![CI](https://github.com/ArmanIvanyan05/qa-automation-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/ArmanIvanyan05/qa-automation-platform/actions/workflows/ci.yml)
[![Python 3.12–3.13](https://img.shields.io/badge/Python-3.12%20%7C%203.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.116%2B-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Coverage](https://img.shields.io/badge/coverage-90.52%25-brightgreen)](#testing)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A portfolio-grade FastAPI platform for OpenAPI-driven API quality control. It imports and validates OpenAPI 3 JSON/YAML specifications, extracts operations, generates deterministic pytest and HTTPX contract tests, safely executes permitted checks, retains run history, and exports JSON or self-contained HTML reports.

## Core features

- JWT access/refresh authentication with Argon2 password hashing, roles, and ownership checks
- OpenAPI 3 JSON/YAML parsing, schema validation, checksum deduplication, and operation discovery
- Deterministic contract tests for status, latency, content type, JSON parsing, and inferred fields
- Automatic execution limited to safe GET, HEAD, and OPTIONS operations by default
- Fixed no-shell pytest subprocess, controlled environment, timeout, and isolated working directory
- SSRF-aware target validation that blocks non-public destinations unless development mode opts in
- PostgreSQL persistence with SQLAlchemy 2 and Alembic; isolated SQLite automated tests
- Run history, aggregate statistics, generated-test ZIP files, JSON reports, and escaped HTML reports
- Server-rendered Jinja2 interface with local CSS and no JavaScript frontend or CDN dependency

## Architecture

The application is a layered monolith: FastAPI routes handle transport concerns, Pydantic schemas define public contracts, services own domain workflows, and SQLAlchemy models enforce persistence constraints. Dependencies provide settings, transactions, identity, role checks, and project ownership.

```text
app/
  api/routes/       HTTP endpoints and dependency wiring
  core/             settings, security, errors, structured logging
  db/               engine and transaction-scoped sessions
  models/           SQLAlchemy entities and constraints
  repositories/     persistence query boundary
  schemas/          Pydantic request/response contracts
  services/         parsing, generation, execution, reports
  templates/static/ Jinja2 pages and local CSS
alembic/             database migrations
tests/unit/          domain and security tests
tests/integration/   in-process API workflows
docs/                design, security, testing, diagrams, ADRs
scripts/             Windows and POSIX developer tasks
```

See [architecture](docs/architecture.md), [API overview](docs/api-overview.md), [ERD](docs/erd.md), and [request flows](docs/request-flow.md).

## Technology stack

Python 3.12/3.13, FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, PostgreSQL, SQLite, PyJWT, pwdlib/Argon2, HTTPX, PyYAML, openapi-spec-validator, Jinja2, pytest, Ruff, MyPy, Docker Compose, and GitHub Actions.

## Security model

- Only explicitly configured HTTP(S) targets are accepted.
- Loopback, private, link-local, reserved, and metadata destinations are blocked by default.
- Redirect following and proxy-environment trust are disabled during checks.
- Uploaded YAML uses safe loading and is never executed as code.
- Mutating operations and unresolved path parameters require manual review.
- Password hashes never enter API responses; JWT type and expiration are validated.
- Reports escape HTML and truncate response/error data; production errors omit stack traces.
- The container runs as a non-root user.

Review the full [threat model, controls, limitations, and deployment guidance](docs/security.md).

## Local setup — Windows PowerShell

Python 3.12 or 3.13 is required.

```powershell
Copy-Item .env.example .env
.\scripts\bootstrap.ps1
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>, with Swagger UI at <http://127.0.0.1:8000/docs>.

## Local setup — Linux/macOS

```bash
cp .env.example .env
sh scripts/bootstrap.sh
.venv/bin/python -m uvicorn app.main:app --reload
```

The default local configuration uses SQLite. Set `AQC_DATABASE_URL` to a PostgreSQL SQLAlchemy URL when running against PostgreSQL outside Docker.

## Docker

```bash
docker compose up --build
```

The Compose stack starts PostgreSQL, waits for database health, applies Alembic migrations, and launches the non-root API container on port 8000. Replace development credentials and `AQC_SECRET_KEY` before any non-local deployment.

```bash
docker compose ps
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
docker compose down
```

## Configuration

Settings use the `AQC_` prefix and can be loaded from `.env`.

| Variable | Purpose | Local default |
|---|---|---|
| `AQC_SECRET_KEY` | HS256 signing secret, at least 32 characters | development-only value |
| `AQC_DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./aqc.db` |
| `AQC_ENVIRONMENT` | Runtime environment | `development` |
| `AQC_CORS_ORIGINS` | JSON array of allowed browser origins | `[]` |
| `AQC_ALLOW_PRIVATE_TARGETS` | Controlled local-target override | `false` |
| `AQC_MAX_UPLOAD_BYTES` | OpenAPI upload limit | 2 MiB |
| `AQC_EXECUTION_TIMEOUT_SECONDS` | Generated pytest timeout | 30 seconds |
| `AQC_RESPONSE_TIME_LIMIT_MS` | Generated latency assertion | 3000 ms |

The development signing value is rejected when `AQC_ENVIRONMENT=production`.

## API example

Register and obtain tokens using `/api/v1/auth/register` and `/api/v1/auth/login`, then send the access token as a bearer token:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/projects \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Pet API","base_url":"https://api.example.com"}'

curl -X POST http://127.0.0.1:8000/api/v1/projects/1/specifications/upload \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -F file=@examples/sample-openapi.yaml

curl -X POST http://127.0.0.1:8000/api/v1/projects/1/generate \
  -H "Authorization: Bearer $ACCESS_TOKEN"

curl -X POST http://127.0.0.1:8000/api/v1/projects/1/runs \
  -H "Authorization: Bearer $ACCESS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"environment_name":"staging","target_base_url":"https://api.example.com"}'
```

Download generated tests from `/generated-tests.zip`; retrieve run reports from `/report.json` or `/report.html`. See the [API overview](docs/api-overview.md) for the endpoint map.

## Testing

The verified release suite contains 26 deterministic offline tests with 90.52% application coverage.

```powershell
.\scripts\run_checks.ps1
```

Or run the individual checks:

```bash
ruff format --check .
ruff check .
mypy app
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

The suite covers authentication, authorization boundaries, project CRUD, OpenAPI import, deterministic generation, SSRF rules, state transitions, safe subprocess execution, reports, and an end-to-end run against a local mock API. See [testing strategy](docs/testing-strategy.md).

## CI/CD

[GitHub Actions](.github/workflows/ci.yml) runs on pushes and pull requests and enforces Ruff formatting/lint, strict MyPy, pytest with the 85% coverage gate, Alembic migration validation, Docker image build, and secret scanning.

## Limitations

- Background execution is process-local and not durable across application restarts.
- Version 1 has no team/project sharing model or JWT revocation list.
- DNS rebinding risk requires deployment-level outbound network controls.
- Mutating API operations require explicit manual review and are not automatically executed.
- Rate limiting and TLS termination are expected at a trusted reverse proxy.

## Roadmap

- Durable external execution worker
- Explicit project sharing and team membership
- Signed report artifacts
- Richer response-schema assertions and environment management

## License

Released under the [MIT License](LICENSE).
