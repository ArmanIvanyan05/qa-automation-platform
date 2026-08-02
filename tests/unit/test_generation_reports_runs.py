from dataclasses import dataclass

import pytest

from app.core.exceptions import AppError
from app.models.entities import RunStatus
from app.services.generation import generate_test_source, generation_status, safe_test_name
from app.services.reports import calculate_stats
from app.services.runs import ensure_transition


def test_generation_is_deterministic_and_safe() -> None:
    first = generate_test_source(operation_id="List Pets!", method="GET", path="/pets")
    assert first == generate_test_source(operation_id="List Pets!", method="GET", path="/pets")
    assert "def test_list_pets" in first and "pytest.skip" not in first
    assert "pytest.skip" in generate_test_source(
        operation_id="delete", method="DELETE", path="/pets/1"
    )
    assert generation_status("GET", "/pets") == "ready"
    assert generation_status("GET", "/pets/{id}") == "manual_review_required"
    assert safe_test_name("!!!") == "test_operation"


def test_state_transitions() -> None:
    ensure_transition(RunStatus.pending, RunStatus.running)
    ensure_transition(RunStatus.running, RunStatus.completed)
    with pytest.raises(AppError):
        ensure_transition(RunStatus.completed, RunStatus.running)


@dataclass
class Result:
    status: str
    duration_ms: float


def test_report_calculations() -> None:
    stats = calculate_stats([Result("passed", 10), Result("failed", 30), Result("skipped", 20)])
    assert stats == {
        "total": 3,
        "passed": 1,
        "failed": 1,
        "skipped": 1,
        "pass_rate": 33.33,
        "average_duration_ms": 20.0,
    }
    assert calculate_stats([])["pass_rate"] == 0
