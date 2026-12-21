"""FastAPI application factory and entry point.

Run locally:  python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
"""

import contextlib
import secrets
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from app import __version__
from app.auth import LoginRequired, LoginThrottle
from app.config import Settings, check_production_settings, get_settings
from app.database import make_engine, make_session_factory
from app.deps import get_today
from app.routes import admin, api, web
from app.templating import templates

STATIC_DIR = Path(__file__).parent / "static"
MAX_BODY_BYTES = 1_000_000  # forms and API requests are small; MCP has its own limit

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
# No scripts at all on our pages; styles only from our own CSS file.
CSP = ("default-src 'self'; script-src 'none'; style-src 'self'; img-src 'self' data:; "
       "form-action 'self'; frame-ancestors 'none'; base-uri 'self'; object-src 'none'")


def _wants_json(request: Request) -> bool:
    return request.url.path.startswith(("/api/", "/healthz", "/mcp"))


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    check_production_settings(settings)  # fail fast on missing/placeholder secrets
    engine = make_engine(settings.database_url)
    session_factory = make_session_factory(engine)

    mcp_server = None
    if settings.mcp_enabled:
        # Optional read-only MCP adapter, sharing this app's session factory and services.
        from integrations.mcp_server import build_mcp_server, transport_security

        def today_for_tools():
            # Honour the same dependency override as the web/API (deterministic tests).
            return app.dependency_overrides.get(get_today, get_today)()

        mcp_server = build_mcp_server(session_factory, today_for_tools)

    @contextlib.asynccontextmanager
    async def lifespan(_app: FastAPI):
        async with contextlib.AsyncExitStack() as stack:
            if mcp_server is not None:
                await stack.enter_async_context(mcp_server.session_manager.run())
            yield
        engine.dispose()

    app = FastAPI(
        lifespan=lifespan,
        title=settings.app_name,
        version=__version__,
        # Interactive API docs are disabled in production to limit exposed surface.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.login_throttle = LoginThrottle(settings.login_max_failures, settings.login_lockout_seconds)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BODY_BYTES and not request.url.path.startswith("/mcp"):
            return PlainTextResponse("Request too large", status_code=413)
        response = await call_next(request)
        for name, value in SECURITY_HEADERS.items():
            response.headers.setdefault(name, value)
        if not request.url.path.startswith("/docs"):
            response.headers.setdefault("Content-Security-Policy", CSP)
        if settings.is_production:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        return response

    # Signed cookie session: HttpOnly always, SameSite=Lax, Secure in production (HTTPS).
    # In development without a configured secret, a random per-process secret is used.
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret or secrets.token_urlsafe(48),
        session_cookie="grantfinder_session",
        max_age=settings.session_max_age_seconds,
        same_site="lax",
        https_only=settings.is_production,
    )

    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
    app.include_router(admin.router)
    app.include_router(web.router)
    app.include_router(api.router)

    if mcp_server is not None:
        # Streamable HTTP, stateless, plain JSON responses: suits read-only tools and proxies.
        # The route is added at the exact path /mcp (no redirect to /mcp/).
        mcp_app = mcp_server.streamable_http_app(
            streamable_http_path="/mcp",
            stateless_http=True,
            json_response=True,
            transport_security=transport_security(settings.mcp_allowed_hosts, settings.mcp_allowed_origins),
        )
        app.router.routes.extend(mcp_app.routes)

    @app.get("/healthz", tags=["operations"])
    def healthz() -> dict[str, str]:
        """Minimal liveness check. Exposes no configuration or diagnostics."""
        return {"status": "ok"}

    @app.exception_handler(LoginRequired)
    async def login_required(request: Request, exc: LoginRequired):
        if request.method == "GET":
            return admin.login_redirect(request)
        return templates.TemplateResponse(
            request, "error.html",
            {"status_code": 403, "message": "You must be signed in as administrator to change data."},
            status_code=403,
        )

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
