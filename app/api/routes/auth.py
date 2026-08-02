import jwt
from fastapi import APIRouter
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.api.dependencies import Config, CurrentUser, Db
from app.core.exceptions import AppError
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.models.entities import User
from app.schemas.api import LoginRequest, RefreshRequest, TokenPair, UserCreate, UserRead

router = APIRouter(prefix="/auth", tags=["authentication"])


def token_pair(user: User, settings: Config) -> TokenPair:
    return TokenPair(
        access_token=create_token(str(user.id), "access", settings),
        refresh_token=create_token(str(user.id), "refresh", settings),
    )


@router.post("/register", response_model=UserRead, status_code=201)
def register(data: UserCreate, db: Db) -> User:
    user = User(email=str(data.email).lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AppError("email_exists", "An account with this email already exists", 409) from exc
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenPair)
def login(data: LoginRequest, db: Db, settings: Config) -> TokenPair:
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None or not user.is_active or not verify_password(data.password, user.password_hash):
        raise AppError("invalid_credentials", "Invalid email or password", 401)
    return token_pair(user, settings)


@router.post("/refresh", response_model=TokenPair)
def refresh(data: RefreshRequest, db: Db, settings: Config) -> TokenPair:
    try:
        user_id = int(decode_token(data.refresh_token, "refresh", settings))
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise AppError("invalid_token", "Invalid or expired refresh token", 401) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError("invalid_token", "Invalid or expired refresh token", 401)
    return token_pair(user, settings)


@router.get("/me", response_model=UserRead)
def me(user: CurrentUser) -> User:
    return user
