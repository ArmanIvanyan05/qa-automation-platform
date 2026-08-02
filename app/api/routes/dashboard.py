from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select

from app.api.dependencies import CurrentUser, Db
from app.models.entities import ApiSpecification, GeneratedTest, Project, Role, TestResult, TestRun

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
templates = Jinja2Templates(directory="app/templates")


def project_filter(user: CurrentUser):  # type: ignore[no-untyped-def]
    return True if user.role == Role.admin else Project.owner_id == user.id


@router.get("/statistics")
def statistics(db: Db, user: CurrentUser) -> dict[str, object]:
    allowed = select(Project.id).where(project_filter(user))
    projects = db.scalar(select(func.count(Project.id)).where(project_filter(user))) or 0
    specifications = (
        db.scalar(
            select(func.count(ApiSpecification.id)).where(ApiSpecification.project_id.in_(allowed))
        )
        or 0
    )
    generated = (
        db.scalar(select(func.count(GeneratedTest.id)).where(GeneratedTest.project_id.in_(allowed)))
        or 0
    )
    runs = db.scalars(
        select(TestRun)
        .where(TestRun.project_id.in_(allowed))
        .order_by(TestRun.created_at.desc())
        .limit(10)
    ).all()
    totals = db.execute(
        select(func.count(TestResult.id), func.sum(TestResult.duration_ms))
        .join(TestRun)
        .where(TestRun.project_id.in_(allowed))
    ).one()
    passed = (
        db.scalar(
            select(func.count(TestResult.id))
            .join(TestRun)
            .where(TestRun.project_id.in_(allowed), TestResult.status == "passed")
        )
        or 0
    )
    failed = (
        db.scalar(
            select(func.count(TestResult.id))
            .join(TestRun)
            .where(TestRun.project_id.in_(allowed), TestResult.status == "failed")
        )
        or 0
    )
    skipped = (
        db.scalar(
            select(func.count(TestResult.id))
            .join(TestRun)
            .where(TestRun.project_id.in_(allowed), TestResult.status == "skipped")
        )
        or 0
    )
    total = int(totals[0] or 0)
    return {
        "total_projects": projects,
        "total_specifications": specifications,
        "total_generated_tests": generated,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "pass_rate": round(passed / total * 100, 2) if total else 0.0,
        "average_duration_ms": round(float(totals[1] or 0) / total, 2) if total else 0.0,
        "recent_runs": [
            {
                "id": run.id,
                "project_id": run.project_id,
                "status": run.status,
                "total": run.total,
                "passed": run.passed,
                "failed": run.failed,
            }
            for run in runs
        ],
    }


@router.get("/page", include_in_schema=False)
def statistics_page(request: Request, db: Db, user: CurrentUser):  # type: ignore[no-untyped-def]
    return templates.TemplateResponse(
        request, "statistics.html", {"statistics": statistics(db, user), "user": user}
    )
