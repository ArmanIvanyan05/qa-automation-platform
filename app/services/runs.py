from app.core.exceptions import AppError
from app.models.entities import RunStatus

TRANSITIONS = {
    RunStatus.pending: {RunStatus.running, RunStatus.cancelled},
    RunStatus.running: {RunStatus.completed, RunStatus.failed, RunStatus.cancelled},
    RunStatus.completed: set(),
    RunStatus.failed: set(),
    RunStatus.cancelled: set(),
}


def ensure_transition(current: RunStatus, new: RunStatus) -> None:
    if new not in TRANSITIONS[current]:
        raise AppError(
            "invalid_run_transition", f"Cannot transition from {current.value} to {new.value}", 409
        )
