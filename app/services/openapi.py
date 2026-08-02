import hashlib
import json
from dataclasses import dataclass
from typing import Any

import yaml
from openapi_spec_validator import validate

from app.core.exceptions import AppError

HTTP_METHODS = {"get", "head", "options", "post", "put", "patch", "delete"}


@dataclass(frozen=True)
class ParsedSpec:
    document: dict[str, Any]
    raw: str
    format: str
    version: str
    checksum: str


def parse_spec(raw: str, filename: str | None = None) -> ParsedSpec:
    if not raw.strip():
        raise AppError("empty_specification", "Specification is empty")
    try:
        if filename and filename.lower().endswith(".json"):
            document = json.loads(raw)
            fmt = "json"
        else:
            document = yaml.safe_load(raw)
            fmt = "json" if raw.lstrip().startswith("{") else "yaml"
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise AppError("parse_error", f"Specification could not be parsed: {exc}") from exc
    if not isinstance(document, dict):
        raise AppError("invalid_specification", "Specification root must be an object")
    version = document.get("openapi")
    if not isinstance(version, str) or not version.startswith("3."):
        raise AppError("unsupported_version", "Only OpenAPI 3.x is supported")
    if not isinstance(document.get("paths"), dict) or not document["paths"]:
        raise AppError("missing_paths", "Specification must define at least one path")
    try:
        validate(document)
    except Exception as exc:
        raise AppError("schema_validation_error", f"OpenAPI validation failed: {exc}") from exc
    canonical = json.dumps(document, sort_keys=True, separators=(",", ":"))
    return ParsedSpec(document, raw, fmt, version, hashlib.sha256(canonical.encode()).hexdigest())


def extract_operations(document: dict[str, Any]) -> list[dict[str, Any]]:
    security = document.get("security", [])
    operations: list[dict[str, Any]] = []
    for path in sorted(document["paths"]):
        path_item = document["paths"][path]
        if not isinstance(path_item, dict):
            continue
        for method in sorted(HTTP_METHODS):
            operation = path_item.get(method)
            if not isinstance(operation, dict):
                continue
            operation_id = (
                operation.get("operationId")
                or f"{method}_{path.strip('/').replace('/', '_').replace('{', '').replace('}', '') or 'root'}"
            )
            responses = operation.get("responses", {})
            success_codes = sorted(
                int(code) for code in responses if str(code).isdigit() and 200 <= int(code) < 300
            )
            required_fields: list[str] = []
            for code in (str(item) for item in success_codes):
                response = responses.get(code, {})
                schema = response.get("content", {}).get("application/json", {}).get("schema", {})
                if isinstance(schema, dict) and isinstance(schema.get("required"), list):
                    required_fields = [str(item) for item in schema["required"]]
                    break
            operations.append(
                {
                    "operation_id": str(operation_id)[:255],
                    "method": method.upper(),
                    "path": path,
                    "summary": operation.get("summary"),
                    "tags": operation.get("tags", []),
                    "requires_authentication": bool(operation.get("security", security)),
                    "success_status_codes": success_codes,
                    "required_response_fields": required_fields,
                }
            )
    return operations
