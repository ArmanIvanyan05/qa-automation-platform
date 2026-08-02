# Testing strategy

Unit tests cover cryptography/JWT behavior, URL policy, parser/extraction, deterministic generation, run transitions, and calculations. Integration tests use a temporary SQLite database and FastAPI's in-process client for authentication, authorization, CRUD, import, generation, and reporting. Tests require no internet. CI enforces formatting, lint, strict MyPy, at least 85% branch-aware application coverage, migration creation, Docker build, and secret scanning.
