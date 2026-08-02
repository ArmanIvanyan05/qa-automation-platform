import re

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def safe_test_name(operation_id: str) -> str:
    value = re.sub(r"[^a-zA-Z0-9_]+", "_", operation_id).strip("_").lower()
    return f"test_{value or 'operation'}"


def generate_test_source(
    *,
    operation_id: str,
    method: str,
    path: str,
    success_codes: list[int] | None = None,
    required_fields: list[str] | None = None,
    response_time_ms: int = 3000,
) -> str:
    name = safe_test_name(operation_id)
    codes = sorted(set(success_codes or list(range(200, 300))))
    fields = sorted(set(required_fields or []))
    manual = method.upper() not in SAFE_METHODS or "{" in path
    marker = (
        '\n    pytest.skip("Manual review required: unsafe method or unresolved path parameters")'
        if manual
        else ""
    )
    return f'''"""Generated deterministically by API Quality Control Platform."""
import os
import time

import httpx
import pytest


def {name}() -> None:{marker}
    base_url = os.environ["AQC_TARGET_BASE_URL"].rstrip("/")
    started = time.perf_counter()
    response = httpx.request({method.upper()!r}, base_url + {path!r}, timeout=10.0, follow_redirects=False)
    duration_ms = (time.perf_counter() - started) * 1000
    assert response.status_code in {codes!r}
    assert duration_ms < {response_time_ms}
    content_type = response.headers.get("content-type", "").lower()
    if "json" in content_type:
        payload = response.json()
        if isinstance(payload, dict):
            assert all(field in payload for field in {fields!r})
'''


def generation_status(method: str, path: str) -> str:
    return (
        "ready" if method.upper() in SAFE_METHODS and "{" not in path else "manual_review_required"
    )
