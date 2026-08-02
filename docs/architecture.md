# Architecture

FastAPI routes validate transport input and delegate domain work to typed services. Pydantic schemas define public contracts; SQLAlchemy models own persistence constraints; dependencies provide sessions, settings, identity, RBAC, and ownership. PostgreSQL is the deployed store and SQLite is restricted to deterministic tests. BackgroundTasks is the version-1 process-local execution coordinator.

The application is stateless except for its database. OpenAPI parsing uses safe YAML loading and structural validation. Generated source is stored for auditability. Network destinations cross a dedicated SSRF validation boundary before execution.
