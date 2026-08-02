import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import text

from app.api.routes import auth, dashboard, projects, quality, specifications
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.db.session import engine

configure_logging()
logger = logging.getLogger(__name__)
templates = Jinja2Templates(directory="app/templates")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version="1.0.0", docs_url="/docs", redoc_url="/redoc")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )
    app.mount("/static", StaticFiles(directory="app/static"), name="static")

    @app.middleware("http")
    async def request_id(request: Request, call_next: Callable[[Request], Awaitable[object]]):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))[:100]
        request.state.request_id = request_id
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("Unhandled request error", extra={"request_id": request_id})
            response = JSONResponse(
                {
                    "error": {
                        "code": "internal_error",
                        "message": "An unexpected error occurred",
                        "request_id": request_id,
                    }
                },
                status_code=500,
            )
        response.headers["X-Request-ID"] = request_id  # type: ignore[attr-defined]
        return response

    @app.exception_handler(AppError)
    async def app_error(request: Request, exc: AppError) -> JSONResponse:
        request_id = getattr(request.state, "request_id", request.headers.get("x-request-id", ""))
        return JSONResponse(
            {"error": {"code": exc.code, "message": exc.message, "request_id": request_id}},
            status_code=exc.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            {
                "error": {
                    "code": "validation_error",
                    "message": "Request validation failed",
                    "request_id": request.state.request_id,
                    "details": exc.errors(),
                }
            },
            status_code=422,
        )

    @app.get("/", include_in_schema=False)
    def root(request: Request):  # type: ignore[no-untyped-def]
        return templates.TemplateResponse(request, "root.html")

    @app.get("/health", tags=["operations"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready", tags=["operations"])
    def ready() -> dict[str, str]:
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except Exception as exc:
            raise AppError("not_ready", "Database is unavailable", 503) from exc
        return {"status": "ready"}

    @app.get("/dashboard", include_in_schema=False)
    def dashboard_page(request: Request):  # type: ignore[no-untyped-def]
        return templates.TemplateResponse(request, "dashboard.html")

    prefix = "/api/v1"
    app.include_router(auth.router, prefix=prefix)
    app.include_router(dashboard.router, prefix=prefix)
    app.include_router(projects.router, prefix=prefix)
    app.include_router(specifications.router, prefix=prefix)
    app.include_router(quality.router, prefix=prefix)
    return app


app = create_app()
