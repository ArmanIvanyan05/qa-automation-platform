import enum
from datetime import UTC, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Role(enum.StrEnum):
    admin = "admin"
    qa = "qa"
    viewer = "viewer"


class RunStatus(enum.StrEnum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class User(Base, TimestampMixin):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.qa, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    projects: Mapped[list["Project"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )


class Project(Base, TimestampMixin):
    __tablename__ = "projects"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    description: Mapped[str | None] = mapped_column(String(1000))
    base_url: Mapped[str] = mapped_column(String(2048))
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )
    owner: Mapped[User] = relationship(back_populates="projects")
    specifications: Mapped[list["ApiSpecification"]] = relationship(cascade="all, delete-orphan")
    generated_tests: Mapped[list["GeneratedTest"]] = relationship(cascade="all, delete-orphan")
    runs: Mapped[list["TestRun"]] = relationship(cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint("owner_id", "name", name="uq_project_owner_name"),)


class ApiSpecification(Base, TimestampMixin):
    __tablename__ = "api_specifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    original_filename: Mapped[str | None] = mapped_column(String(255))
    format: Mapped[str] = mapped_column(String(10))
    raw_content: Mapped[str] = mapped_column(Text)
    parsed_version: Mapped[str] = mapped_column(String(30))
    checksum: Mapped[str] = mapped_column(String(64), index=True)
    validation_status: Mapped[str] = mapped_column(String(20), default="valid")
    validation_errors: Mapped[list[dict[str, object]]] = mapped_column(JSON, default=list)
    operations: Mapped[list["ApiOperation"]] = relationship(cascade="all, delete-orphan")
    __table_args__ = (UniqueConstraint("project_id", "checksum", name="uq_spec_project_checksum"),)


class ApiOperation(Base):
    __tablename__ = "api_operations"
    id: Mapped[int] = mapped_column(primary_key=True)
    specification_id: Mapped[int] = mapped_column(
        ForeignKey("api_specifications.id", ondelete="CASCADE"), index=True
    )
    operation_id: Mapped[str] = mapped_column(String(255))
    method: Mapped[str] = mapped_column(String(10))
    path: Mapped[str] = mapped_column(String(2048))
    summary: Mapped[str | None] = mapped_column(String(500))
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    requires_authentication: Mapped[bool] = mapped_column(Boolean, default=False)
    success_status_codes: Mapped[list[int]] = mapped_column(JSON, default=list)
    required_response_fields: Mapped[list[str]] = mapped_column(JSON, default=list)
    __table_args__ = (
        UniqueConstraint(
            "specification_id", "method", "path", name="uq_operation_spec_method_path"
        ),
    )


class GeneratedTest(Base, TimestampMixin):
    __tablename__ = "generated_tests"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    operation_id: Mapped[int] = mapped_column(
        ForeignKey("api_operations.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(255))
    source_code: Mapped[str] = mapped_column(Text)
    generation_status: Mapped[str] = mapped_column(String(40))


class TestRun(Base, TimestampMixin):
    __tablename__ = "test_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[RunStatus] = mapped_column(
        Enum(RunStatus), default=RunStatus.pending, index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    environment_name: Mapped[str] = mapped_column(String(100))
    target_base_url: Mapped[str] = mapped_column(String(2048))
    total: Mapped[int] = mapped_column(Integer, default=0)
    passed: Mapped[int] = mapped_column(Integer, default=0)
    failed: Mapped[int] = mapped_column(Integer, default=0)
    skipped: Mapped[int] = mapped_column(Integer, default=0)
    duration_seconds: Mapped[float] = mapped_column(Float, default=0)
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    results: Mapped[list["TestResult"]] = relationship(cascade="all, delete-orphan")


class TestResult(Base, TimestampMixin):
    __tablename__ = "test_results"
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("test_runs.id", ondelete="CASCADE"), index=True)
    generated_test_id: Mapped[int] = mapped_column(ForeignKey("generated_tests.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    request_method: Mapped[str] = mapped_column(String(10))
    request_url: Mapped[str] = mapped_column(String(2048))
    response_status: Mapped[int | None] = mapped_column(Integer)
    duration_ms: Mapped[float] = mapped_column(Float, default=0)
    error_message: Mapped[str | None] = mapped_column(String(2000))
    response_excerpt: Mapped[str | None] = mapped_column(String(2000))


Index("ix_result_run_status", TestResult.run_id, TestResult.status)
