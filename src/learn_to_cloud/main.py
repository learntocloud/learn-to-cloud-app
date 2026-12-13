"""FastAPI application for Learn to Cloud API."""

import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from datetime import UTC, datetime
from pathlib import Path

import fastapi
from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware

from learn_to_cloud.core.auth import init_oauth
from learn_to_cloud.core.azure_auth import close_credential
from learn_to_cloud.core.config import get_web_settings
from learn_to_cloud.core.database import (
    create_engine,
    create_session_maker,
    dispose_engine,
    init_db,
)
from learn_to_cloud.core.github_client import close_github_client
from learn_to_cloud.core.logger import configure_logging
from learn_to_cloud.core.middleware import (
    SecurityHeadersMiddleware,
    TelemetrySanitizationMiddleware,
)
from learn_to_cloud.core.observability import configure_observability
from learn_to_cloud.core.session_cookies import (
    SESSION_COOKIE_NAME,
    SessionResponseMiddleware,
)
from learn_to_cloud.curriculum.catalog import get_curriculum_catalog
from learn_to_cloud.rendering.templates import template_globals, templates
from learn_to_cloud.routes import (
    auth_router,
    health_router,
    htmx_router,
    pages_router,
    users_router,
)
from learn_to_cloud.routes.health_routes import get_code_alembic_head
from learn_to_cloud.services.site_traffic_service import run_site_traffic_job
from learn_to_cloud.services.verification_grader import close_verification_grader
from learn_to_cloud.services.verification_worker import run_verification_worker

# Configure stdlib logging before Azure Monitor adds any logging handlers.
# Azure Monitor must run before fastapi.FastAPI() is instantiated so request
# instrumentation is applied; module-level attribute lookup picks up the
# patched class.
# See: https://learn.microsoft.com/en-us/troubleshoot/azure/azure-monitor/
#      app-insights/telemetry/opentelemetry-troubleshooting-python
configure_logging()
configure_observability()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: fastapi.FastAPI):
    """Create DB engine at startup, dispose on shutdown."""
    app.state.settings = get_web_settings()
    app.state.engine = create_engine(app.state.settings.database)
    app.state.session_maker = create_session_maker(app.state.engine)
    # Parsing migration scripts is cheap once, not on every /ready poll.
    app.state.alembic_code_head = get_code_alembic_head()

    # Fail fast (unlike the alembic head above, a bad/missing curriculum
    # artifact is not tolerated) so a broken deploy never starts serving.
    app.state.curriculum_catalog = get_curriculum_catalog()
    template_globals["curriculum_updated_on"] = app.state.curriculum_catalog.updated_on
    logger.info(
        "init.curriculum_loaded",
        extra={
            "content.curriculum.version": (
                app.state.curriculum_catalog.curriculum_version
            ),
            "content.artifact_schema.version": (
                app.state.curriculum_catalog.artifact_schema_version
            ),
            "content.artifact.hash": app.state.curriculum_catalog.content_hash,
        },
    )

    app.state.init_done = False
    app.state.init_error = None

    try:
        settings = app.state.settings
        async with asyncio.timeout(settings.startup_timeout):
            oauth_task = asyncio.to_thread(init_oauth, settings.oauth)
            db_task = init_db(app.state.engine, settings.database)
            await asyncio.gather(oauth_task, db_task)

        app.state.init_done = True
        logger.info("init.complete")
    except TimeoutError:
        logger.exception(
            "init.timeout",
            extra={"startup.initialized": app.state.init_done},
        )
        raise RuntimeError("Application startup timed out") from None
    except Exception as e:
        app.state.init_error = str(e)
        logger.exception("init.failed")
        raise

    try:
        app.state.verification_worker = asyncio.create_task(
            run_verification_worker(
                app.state.session_maker, app.state.settings.verification_worker
            ),
            name="verification-worker",
        )
        if settings.site_traffic.enabled:
            app.state.site_traffic_job = asyncio.create_task(
                run_site_traffic_job(app.state.session_maker, settings.site_traffic),
                name="site-traffic-job",
            )
        yield
    finally:
        tasks = [
            task
            for task in (
                getattr(app.state, "verification_worker", None),
                getattr(app.state, "site_traffic_job", None),
            )
            if task is not None
        ]
        try:
            for task in tasks:
                task.cancel()
            for task in tasks:
                with suppress(asyncio.CancelledError):
                    await task
        finally:
            await close_verification_grader()
            await close_github_client()
            await dispose_engine(app.state.engine)
            if (
                app.state.settings.database.use_azure_postgres
                or app.state.settings.site_traffic.enabled
            ):
                await close_credential()


_settings = get_web_settings()

app = fastapi.FastAPI(
    title="Learn to Cloud API",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=(
        "/docs"
        if _settings.web_security.enable_docs or _settings.is_development
        else None
    ),
    redoc_url=(
        "/redoc"
        if _settings.web_security.enable_docs or _settings.is_development
        else None
    ),
    openapi_url=(
        "/openapi.json"
        if _settings.web_security.enable_docs or _settings.is_development
        else None
    ),
)


@app.exception_handler(RequestValidationError)
def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Handler for request validation errors."""
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()},
    )


@app.exception_handler(404)
def not_found_handler(
    request: Request, exc: StarletteHTTPException
) -> HTMLResponse | JSONResponse:
    """Render nice 404 page for browsers, JSON for API clients."""
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=exc.headers,
        )
    return templates.TemplateResponse(
        request,
        "pages/404.html",
        {"user": None, "now": datetime.now(UTC)},
        status_code=404,
    )


@app.exception_handler(Exception)
def global_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Last-resort handler for unhandled exceptions."""
    logger.error("unhandled.exception", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again."},
    )


app.add_middleware(TelemetrySanitizationMiddleware)
app.add_middleware(SessionResponseMiddleware)
app.add_middleware(
    SessionMiddleware,
    secret_key=_settings.session.secret_key,
    session_cookie=SESSION_COOKIE_NAME,
    max_age=_settings.session.oauth_state_max_age_seconds,
    same_site="lax",
    https_only=_settings.web_security.require_https,
)

app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(SecurityHeadersMiddleware)

if _settings.is_development:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-Duration-Ms", "X-Request-Id"],
        max_age=600,
    )

_static_dir = Path(__file__).parent / "static"
if _static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(_static_dir)), name="static")


_favicon_ico = _static_dir / "favicon.ico"
_apple_touch_icon = _static_dir / "apple-touch-icon.png"
_icon_cache = "public, max-age=86400, immutable"


@app.get("/favicon.ico", include_in_schema=False)
async def favicon_ico() -> FileResponse:
    """Serve favicon.ico from static assets."""
    return FileResponse(
        _favicon_ico,
        media_type="image/x-icon",
        headers={"Cache-Control": _icon_cache},
    )


@app.get("/apple-touch-icon.png", include_in_schema=False)
@app.get("/apple-touch-icon-precomposed.png", include_in_schema=False)
async def apple_touch_icon() -> FileResponse:
    """Serve apple-touch-icon.png from static assets."""
    return FileResponse(
        _apple_touch_icon,
        media_type="image/png",
        headers={"Cache-Control": _icon_cache},
    )


app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(htmx_router)
# Must be last to avoid catching API routes
app.include_router(pages_router)
