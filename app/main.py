"""FastAPI application factory and entry point.

Run locally:  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
"""

from fastapi import FastAPI

from app import __version__
from app.config import Settings, get_settings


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

    @app.get("/healthz", tags=["operations"])
    def healthz() -> dict[str, str]:
        """Minimal liveness check. Exposes no configuration or diagnostics."""
        return {"status": "ok"}

    return app


app = create_app()
