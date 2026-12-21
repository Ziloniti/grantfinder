"""FastAPI application factory and entry point.

Run locally:  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
"""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from app import __version__
from app.config import Settings, get_settings
from app.database import make_engine, make_session_factory
from app.routes import web
from app.templating import templates

STATIC_DIR = Path(__file__).parent / "static"


def _wants_json(request: Request) -> bool:
    return request.url.path.startswith(("/api/", "/healthz", "/mcp"))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    is_production = settings.environment == "production"

    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        # Interactive API docs are disabled in production to limit exposed surface.
        docs_url=None if is_production else "/docs",
        redoc_url=None,
        openapi_url=None if is_production else "/openapi.json",
    )
    app.state.settings = settings
    app.state.engine = make_engine(settings.database_url)
    app.state.session_factory = make_session_factory(app.state.engine)

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(web.router)

    @app.get("/healthz", tags=["operations"])
    def healthz() -> dict[str, str]:
        """Minimal liveness check. Exposes no configuration or diagnostics."""
        return {"status": "ok"}

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException):
        if _wants_json(request):
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code,
                                headers=getattr(exc, "headers", None))
        return templates.TemplateResponse(
            request, "error.html",
            {"status_code": exc.status_code,
             "message": "Page not found." if exc.status_code == 404 else str(exc.detail)},
            status_code=exc.status_code,
        )

    return app


app = create_app()
