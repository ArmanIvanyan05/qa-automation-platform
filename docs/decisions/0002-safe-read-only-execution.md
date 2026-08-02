# ADR 0002: Read-only automatic execution

Status: accepted. Only GET, HEAD, and OPTIONS without unresolved path parameters execute automatically. Mutating operations remain generated but require explicit review because OpenAPI rarely provides enough context to prove a request harmless.
