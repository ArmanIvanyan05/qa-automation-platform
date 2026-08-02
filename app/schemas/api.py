from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl

from app.models.entities import Role, RunStatus


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    role: Role
    is_active: bool


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    base_url: HttpUrl


class ProjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    base_url: HttpUrl | None = None


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str | None
    base_url: str
    owner_id: int
    created_at: datetime
    updated_at: datetime


class RawSpecRequest(BaseModel):
    content: str = Field(min_length=1)
    filename: str | None = Field(default=None, max_length=255)


class RunCreate(BaseModel):
    environment_name: str = Field(default="default", min_length=1, max_length=100)
    target_base_url: HttpUrl | None = None


class RunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    project_id: int
    status: RunStatus
    total: int
    passed: int
    failed: int
    skipped: int
    duration_seconds: float
