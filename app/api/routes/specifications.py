from pathlib import PurePath

from fastapi import APIRouter, File, UploadFile
from sqlalchemy import select

from app.api.dependencies import Config, Db, EditableProject
from app.core.exceptions import AppError
from app.models.entities import ApiOperation, ApiSpecification, Project
from app.schemas.api import RawSpecRequest
from app.services.openapi import extract_operations, parse_spec

router = APIRouter(prefix="/projects/{project_id}/specifications", tags=["specifications"])


def persist(raw: str, filename: str | None, project: Project, db: Db) -> ApiSpecification:
    parsed = parse_spec(raw, filename)
    existing = db.scalar(
        select(ApiSpecification).where(
            ApiSpecification.project_id == project.id, ApiSpecification.checksum == parsed.checksum
        )
    )
    if existing:
        raise AppError(
            "duplicate_specification", "This specification is already stored for the project", 409
        )
    safe_filename = PurePath(filename).name[:255] if filename else None
    spec = ApiSpecification(
        project_id=project.id,
        original_filename=safe_filename,
        format=parsed.format,
        raw_content=raw,
        parsed_version=parsed.version,
        checksum=parsed.checksum,
        validation_status="valid",
        validation_errors=[],
    )
    db.add(spec)
    db.flush()
    for item in extract_operations(parsed.document):
        db.add(ApiOperation(specification_id=spec.id, **item))
    db.commit()
    db.refresh(spec)
    return spec


@router.post("/raw", status_code=201)
def upload_raw(
    data: RawSpecRequest, project: EditableProject, db: Db, settings: Config
) -> dict[str, object]:
    if len(data.content.encode()) > settings.max_upload_bytes:
        raise AppError("upload_too_large", "Specification exceeds the upload limit", 413)
    spec = persist(data.content, data.filename, project, db)
    return {
        "id": spec.id,
        "checksum": spec.checksum,
        "version": spec.parsed_version,
        "operations": len(spec.operations),
    }


@router.post("/upload", status_code=201)
async def upload_file(
    project: EditableProject, db: Db, settings: Config, file: UploadFile = File(...)
) -> dict[str, object]:
    if file.content_type not in {
        "application/json",
        "application/yaml",
        "text/yaml",
        "text/x-yaml",
        "application/octet-stream",
    }:
        raise AppError("unsupported_content_type", "Upload must be JSON or YAML", 415)
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise AppError("upload_too_large", "Specification exceeds the upload limit", 413)
    try:
        raw = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AppError("invalid_encoding", "Specification must be UTF-8", 400) from exc
    spec = persist(raw, file.filename, project, db)
    return {
        "id": spec.id,
        "checksum": spec.checksum,
        "version": spec.parsed_version,
        "operations": len(spec.operations),
    }


@router.get("/{specification_id}/operations")
def operations(specification_id: int, project: EditableProject, db: Db) -> list[dict[str, object]]:
    spec = db.get(ApiSpecification, specification_id)
    if spec is None or spec.project_id != project.id:
        raise AppError("not_found", "Specification not found", 404)
    return [
        {
            "id": op.id,
            "operation_id": op.operation_id,
            "method": op.method,
            "path": op.path,
            "summary": op.summary,
            "tags": op.tags,
            "requires_authentication": op.requires_authentication,
        }
        for op in spec.operations
    ]
