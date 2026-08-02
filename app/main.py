import logging
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import text

from app.api.routes import auth, projects, quality, specifications
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging
from app.db.session import engine

configure_logging()
logger = logging.getLogger(__name__)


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

    @app.middleware("http")
    async def request_id(request: Request, call_next: Callable[[Request], Awaitable[object]]):  # type: ignore[no-untyped-def]
        request_id = request.headers.get("x-request-id", str(uuid.uuid4()))[:100]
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

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def root() -> str:
        return """<!doctype html><html><head><meta charset='utf-8'><title>API Quality Control Platform</title><style>body{font-family:system-ui;max-width:800px;margin:4rem auto;padding:1rem;color:#172033}a{margin-right:1rem}</style></head><body><h1>API Quality Control Platform</h1><p>OpenAPI-driven contract testing with safe execution and retained quality reports.</p><nav><a href='/docs'>API docs</a><a href='/health'>Health</a><a href='/ready'>Readiness</a><a href='/dashboard'>Dashboard</a></nav></body></html>"""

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

    @app.get("/dashboard", response_class=HTMLResponse, include_in_schema=False)
    def dashboard() -> str:
        return "<!doctype html><html><body><h1>Quality dashboard</h1><p>Authenticate through the REST API to manage projects and inspect reports.</p><a href='/docs'>Open API documentation</a></body></html>"

    prefix = "/api/v1"
    app.include_router(auth.router, prefix=prefix)
    app.include_router(projects.router, prefix=prefix)
    app.include_router(specifications.router, prefix=prefix)
    app.include_router(quality.router, prefix=prefix)
    return app


app = create_app()
