import io
import json
import zipfile
from datetime import UTC, datetime
from html import escape
from typing import Any, cast

import httpx
from fastapi import APIRouter, BackgroundTasks, Response
from sqlalchemy import select

from app.api.dependencies import Config, CurrentUser, Db, EditableProject
from app.core.exceptions import AppError
from app.db.session import SessionLocal
from app.models.entities import ApiOperation, GeneratedTest, Project, RunStatus, TestResult, TestRun
from app.schemas.api import RunCreate, RunRead
from app.services.generation import generate_test_source, generation_status
from app.services.reports import calculate_stats
from app.utils.urls import validate_target_url

router = APIRouter(prefix="/projects/{project_id}", tags=["quality"])


@router.post("/generate", status_code=201)
def generate(project: EditableProject, db: Db, settings: Config) -> dict[str, object]:
    operations = db.scalars(
        select(ApiOperation)
        .join_from(ApiOperation, GeneratedTest, isouter=True)
        .where(
            ApiOperation.specification_id.in_(select_project_specs(project.id)),
            GeneratedTest.id.is_(None),
        )
    ).all()
    generated = []
    for operation in operations:
        item = GeneratedTest(
            project_id=project.id,
            operation_id=operation.id,
            name=operation.operation_id,
            source_code=generate_test_source(
                operation_id=operation.operation_id,
                method=operation.method,
                path=operation.path,
                response_time_ms=settings.response_time_limit_ms,
            ),
            generation_status=generation_status(operation.method, operation.path),
        )
        db.add(item)
        generated.append(item)
    db.commit()
    return {
        "generated": len(generated),
        "tests": [
            {"id": item.id, "name": item.name, "status": item.generation_status}
            for item in generated
        ],
    }


def select_project_specs(project_id: int):  # type: ignore[no-untyped-def]
    from app.models.entities import ApiSpecification

    return select(ApiSpecification.id).where(ApiSpecification.project_id == project_id)


@router.get("/generated-tests.zip")
def download_zip(project: EditableProject, db: Db) -> Response:
    tests = db.scalars(
        select(GeneratedTest)
        .where(GeneratedTest.project_id == project.id)
        .order_by(GeneratedTest.id)
    ).all()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for item in tests:
            archive.writestr(f"test_{item.id}_{item.name}.py", item.source_code)
        archive.writestr("requirements.txt", "httpx>=0.28,<1\npytest>=8.4,<9\n")
    return Response(
        buffer.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="project-{project.id}-tests.zip"'},
    )


def execute_run(run_id: int, allow_private: bool) -> None:
    with SessionLocal() as db:
        run = db.get(TestRun, run_id)
        if run is None or run.status != RunStatus.pending:
            return
        run.status, run.started_at = RunStatus.running, datetime.now(UTC)
        db.commit()
        tests = db.scalars(
            select(GeneratedTest).where(
                GeneratedTest.project_id == run.project_id,
                GeneratedTest.generation_status == "ready",
            )
        ).all()
        started = datetime.now(UTC)
        for test in tests:
            operation = db.get(ApiOperation, test.operation_id)
            if operation is None:
                continue
            url = run.target_base_url.rstrip("/") + operation.path
            tick = datetime.now(UTC)
            try:
                with httpx.Client(timeout=10, follow_redirects=False, trust_env=False) as client:
                    response = client.request(operation.method, url)
                duration = (datetime.now(UTC) - tick).total_seconds() * 1000
                ok = 200 <= response.status_code < 300
                result = TestResult(
                    run_id=run.id,
                    generated_test_id=test.id,
                    status="passed" if ok else "failed",
                    request_method=operation.method,
                    request_url=url,
                    response_status=response.status_code,
                    duration_ms=duration,
                    error_message=None if ok else "Unexpected response status",
                    response_excerpt=response.text[:1000],
                )
            except httpx.HTTPError as exc:
                duration = (datetime.now(UTC) - tick).total_seconds() * 1000
                result = TestResult(
                    run_id=run.id,
                    generated_test_id=test.id,
                    status="failed",
                    request_method=operation.method,
                    request_url=url,
                    response_status=None,
                    duration_ms=duration,
                    error_message=str(exc)[:1000],
                    response_excerpt=None,
                )
            db.add(result)
        db.flush()
        stats = calculate_stats(run.results)
        run.total, run.passed, run.failed, run.skipped = (
            int(stats["total"]),
            int(stats["passed"]),
            int(stats["failed"]),
            int(stats["skipped"]),
        )
        run.duration_seconds = (datetime.now(UTC) - started).total_seconds()
        run.completed_at, run.status = datetime.now(UTC), RunStatus.completed
        db.commit()


@router.post("/runs", response_model=RunRead, status_code=202)
def create_run(
    data: RunCreate,
    project: EditableProject,
    db: Db,
    user: CurrentUser,
    settings: Config,
    tasks: BackgroundTasks,
) -> TestRun:
    target = validate_target_url(
        str(data.target_base_url or project.base_url), allow_private=settings.allow_private_targets
    )
    run = TestRun(
        project_id=project.id,
        environment_name=data.environment_name,
        target_base_url=target,
        created_by=user.id,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    tasks.add_task(execute_run, run.id, settings.allow_private_targets)
    return run


def get_owned_run(run_id: int, project: Project, db: Db) -> TestRun:
    run = db.get(TestRun, run_id)
    if run is None or run.project_id != project.id:
        raise AppError("not_found", "Run not found", 404)
    return run


@router.get("/runs/{run_id}/report.json")
def json_report(run_id: int, project: EditableProject, db: Db) -> dict[str, object]:
    run = get_owned_run(run_id, project, db)
    return report_data(project, run)


def report_data(project: Project, run: TestRun) -> dict[str, object]:
    return {
        "project": {"id": project.id, "name": project.name},
        "environment": run.environment_name,
        "target_base_url": run.target_base_url,
        "started_at": run.started_at,
        "completed_at": run.completed_at,
        "status": run.status,
        "statistics": calculate_stats(run.results),
        "results": [
            {
                "status": r.status,
                "method": r.request_method,
                "url": r.request_url,
                "response_status": r.response_status,
                "duration_ms": r.duration_ms,
                "error": r.error_message,
            }
            for r in run.results
        ],
        "generation_metadata": {"generator": "api-quality-control-platform", "version": "1.0.0"},
    }


@router.get("/runs/{run_id}/report.html")
def html_report(run_id: int, project: EditableProject, db: Db) -> Response:
    run = get_owned_run(run_id, project, db)
    data = report_data(project, run)
    results = cast(list[dict[str, Any]], data["results"])
    rows = "".join(
        f"<tr><td>{escape(str(r['method']))}</td><td>{escape(str(r['url']))}</td><td>{escape(str(r['status']))}</td><td>{escape(str(r['response_status']))}</td><td>{r['duration_ms']:.2f}</td><td>{escape(str(r['error'] or ''))}</td></tr>"
        for r in results
    )
    html = f"<!doctype html><html><head><meta charset='utf-8'><title>Run report</title><style>body{{font-family:system-ui;max-width:1100px;margin:2rem auto}}table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:.5rem}}</style></head><body><h1>{escape(project.name)} — Run {run.id}</h1><pre>{escape(json.dumps(data['statistics'], indent=2))}</pre><table><thead><tr><th>Method</th><th>URL</th><th>Status</th><th>HTTP</th><th>ms</th><th>Error</th></tr></thead><tbody>{rows}</tbody></table></body></html>"
    return Response(
        html,
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="run-{run.id}-report.html"'},
    )
