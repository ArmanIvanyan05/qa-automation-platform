import pytest

from app.core.exceptions import AppError
from app.services.openapi import extract_operations, parse_spec

SPEC = """
openapi: 3.0.3
info: {title: Pet API, version: 1.0.0}
paths:
  /pets:
    get:
      operationId: listPets
      summary: List pets
      tags: [pets]
      responses:
        '200': {description: OK}
    post:
      responses:
        '201': {description: Created}
"""


def test_parse_and_extract_are_deterministic() -> None:
    parsed = parse_spec(SPEC, "api.yaml")
    assert parsed.version == "3.0.3" and parsed.format == "yaml" and len(parsed.checksum) == 64
    operations = extract_operations(parsed.document)
    assert [(x["method"], x["operation_id"]) for x in operations] == [
        ("GET", "listPets"),
        ("POST", "post_pets"),
    ]


@pytest.mark.parametrize(
    "raw,code",
    [
        ("{}", "unsupported_version"),
        ("openapi: 3.0.0\ninfo: {title: x, version: x}\npaths: {}", "missing_paths"),
        ("[", "parse_error"),
    ],
)
def test_rejects_invalid_specs(raw: str, code: str) -> None:
    with pytest.raises(AppError) as caught:
        parse_spec(raw)
    assert caught.value.code == code
