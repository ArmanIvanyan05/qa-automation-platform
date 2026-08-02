# Repository Instructions

## Product guardrails

- Build and maintain a production-quality FastAPI API Quality Control Platform.
- Never scan arbitrary networks or implement offensive testing features.
- Only execute application-generated tests with a fixed allowlisted subprocess command.
- Block unsafe schemes, loopback, link-local, metadata, private, reserved, and otherwise non-public targets by default.
- Never log, report, commit, or expose secrets or personal data.

## Engineering standards

- Preserve layered boundaries between HTTP routes, schemas, services, repositories, and persistence models.
- Use explicit typing, Pydantic v2, SQLAlchemy 2.x, and dependency injection.
- Use safe YAML loading, escaped templates, generic authentication errors, and validated JWT token types.
- Tests must be deterministic and offline; SQLite is used for isolated automated tests.
- Maintain at least 85% meaningful coverage of application code.
- Do not broadly suppress Ruff or MyPy errors or exclude important code from coverage.

## Workflow

- Work on `feature/api-quality-control-platform` using conventional commits.
- After each phase: format, lint, type-check, run affected tests, update `PROGRESS.md`, review the diff, scan staged content for secrets, then commit.
- Never force-push, rewrite remote history, delete remote branches, or change global Git configuration.
- Do not commit `.env`, `.venv`, caches, database files, reports, coverage artifacts, IDE metadata, or credentials.
- Record only commands actually run and their true results in `PROGRESS.md`.

## Verification

- Before completion, run all applicable dependency, import, Ruff, MyPy, pytest/coverage, Alembic, API smoke, report, Docker, Compose, secret, and Git checks.
- Document unavailable external checks and known security limitations precisely.
