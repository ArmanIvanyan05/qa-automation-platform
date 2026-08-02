# Security

## Threat model

Primary risks are account compromise, cross-tenant access, malicious specifications, SSRF, unsafe subprocess/network execution, stored HTML injection, secret disclosure, and resource exhaustion.

## Controls

Passwords use Argon2; JWTs are signed, expiring, and type-checked. RBAC and owner checks gate data. Inputs and uploads are length limited. YAML uses `safe_load`; OpenAPI documents are data only. Targets require HTTP(S), reject embedded credentials, and resolve to globally routable addresses by default. Redirect following and proxy environment trust are disabled. Generated mutating/path-parameter tests are manual-review-only. Reports escape HTML and truncate errors/bodies. Docker runs as a non-root user. Logs and API errors omit stack traces and secrets.

## Limitations

DNS rebinding cannot be eliminated without connecting to the validated IP and verifying TLS identity; deploy with network egress controls. JWT revocation is not implemented. Background execution is process-local, not durable, and version 1 does not provide team sharing. The development private-target override must never be enabled in an internet-facing deployment. Rate limiting and CSRF protection require a trusted reverse proxy; the REST API uses bearer tokens rather than cookies.

## Deployment

Use a high-entropy secret manager value, TLS at a trusted reverse proxy, restricted database/network credentials, outbound allowlists, immutable containers, dependency scanning, backups, and centralized sanitized logs. Run migrations once per release before scaling replicas.
