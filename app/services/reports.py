from collections.abc import Iterable
from typing import Protocol


class ResultLike(Protocol):
    status: str
    duration_ms: float


def calculate_stats(results: Iterable[ResultLike]) -> dict[str, float | int]:
    items = list(results)
    passed = sum(item.status == "passed" for item in items)
    failed = sum(item.status == "failed" for item in items)
    skipped = sum(item.status == "skipped" for item in items)
    total = len(items)
    return {
        "total": total,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "pass_rate": round(passed / total * 100, 2) if total else 0.0,
        "average_duration_ms": round(sum(item.duration_ms for item in items) / total, 2)
        if total
        else 0.0,
    }
