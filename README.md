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

## Database migrations

Run `alembic upgrade head`; inspect with `alembic current`.

## API workflow

Register at `POST /api/v1/auth/register`, log in at `/api/v1/auth/login`, then use the bearer access token to create a project, import a spec, generate tests, and create a run. See [API overview](docs/api-overview.md).

## Quality checks

```text
ruff format --check .
ruff check .
mypy app
pytest --cov=app --cov-report=term-missing --cov-fail-under=85
```

## Architecture and documentation

The layered layout separates routes, schemas, services, persistence models, and infrastructure. Detailed documentation is under `docs/`, including architecture, security, testing, ERD, request flows, and ADRs.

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
