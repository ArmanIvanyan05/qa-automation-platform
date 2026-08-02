from app.api.routes.quality import report_data
from app.models.entities import Project, RunStatus
from app.models.entities import TestResult as ResultModel
from app.models.entities import TestRun as RunModel


def test_report_data_contains_safe_metadata() -> None:
    project = Project(id=1, name="Example", base_url="https://example.com", owner_id=1)
    run = RunModel(
        id=2,
        project_id=1,
        environment_name="staging",
        target_base_url="https://example.com",
        created_by=1,
        status=RunStatus.completed,
    )
    run.results = [
        ResultModel(
            generated_test_id=1,
            status="passed",
            request_method="GET",
            request_url="https://example.com/health",
            response_status=200,
            duration_ms=4.2,
        )
    ]
    data = report_data(project, run)
    assert data["project"] == {"id": 1, "name": "Example"}
    assert data["statistics"]["pass_rate"] == 100.0  # type: ignore[index]
    assert data["generation_metadata"] == {
        "generator": "api-quality-control-platform",
        "version": "1.0.0",
    }
