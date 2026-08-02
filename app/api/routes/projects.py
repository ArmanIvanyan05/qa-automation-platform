from fastapi import APIRouter, Query, Response
from sqlalchemy import func, select

from app.api.dependencies import Config, CurrentUser, Db, EditableProject
from app.core.exceptions import AppError
from app.models.entities import Project, Role
from app.schemas.api import ProjectCreate, ProjectRead, ProjectUpdate
from app.utils.urls import validate_target_url

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectRead, status_code=201)
def create_project(data: ProjectCreate, db: Db, user: CurrentUser, settings: Config) -> Project:
    if user.role == Role.viewer:
        raise AppError("forbidden", "Viewer accounts are read-only", 403)
    base_url = validate_target_url(
        str(data.base_url), allow_private=settings.allow_private_targets, resolve_dns=False
    )
    project = Project(
        name=data.name, description=data.description, base_url=base_url, owner_id=user.id
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("")
def list_projects(
    db: Db,
    user: CurrentUser,
    name: str | None = Query(default=None, max_length=120),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> dict[str, object]:
    query = select(Project)
    count = select(func.count(Project.id))
    if user.role != Role.admin:
        query = query.where(Project.owner_id == user.id)
        count = count.where(Project.owner_id == user.id)
    if name:
        query = query.where(Project.name.ilike(f"%{name}%"))
        count = count.where(Project.name.ilike(f"%{name}%"))
    items = db.scalars(
        query.order_by(Project.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "items": [ProjectRead.model_validate(item) for item in items],
        "total": db.scalar(count) or 0,
        "page": page,
        "page_size": page_size,
    }


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(project_id: int, db: Db, user: CurrentUser) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise AppError("not_found", "Project not found", 404)
    if user.role != Role.admin and project.owner_id != user.id:
        raise AppError("forbidden", "You do not have access to this project", 403)
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    data: ProjectUpdate, project: EditableProject, db: Db, settings: Config
) -> Project:
    changes = data.model_dump(exclude_unset=True)
    if changes.get("base_url") is not None:
        changes["base_url"] = validate_target_url(
            str(changes["base_url"]),
            allow_private=settings.allow_private_targets,
            resolve_dns=False,
        )
    for key, value in changes.items():
        setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=204)
def delete_project(project: EditableProject, db: Db) -> Response:
    db.delete(project)
    db.commit()
    return Response(status_code=204)
