from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.security import decode_token
from app.db.session import get_db
from app.models.entities import Project, Role, User

bearer = HTTPBearer(auto_error=False)
Db = Annotated[Session, Depends(get_db)]
Config = Annotated[Settings, Depends(get_settings)]


def current_user(
    db: Db,
    settings: Config,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    if credentials is None:
        raise AppError("not_authenticated", "Authentication required", 401)
    try:
        user_id = int(decode_token(credentials.credentials, "access", settings))
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise AppError("not_authenticated", "Invalid or expired access token", 401) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError("not_authenticated", "Invalid or expired access token", 401)
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def editable_project(project_id: int, db: Db, user: CurrentUser) -> Project:
    project = db.get(Project, project_id)
    if project is None:
        raise AppError("not_found", "Project not found", 404)
    if user.role != Role.admin and project.owner_id != user.id:
        raise AppError("forbidden", "You do not have access to this project", 403)
    if user.role == Role.viewer:
        raise AppError("forbidden", "Viewer accounts are read-only", 403)
    return project


EditableProject = Annotated[Project, Depends(editable_project)]
