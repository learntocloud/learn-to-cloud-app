"""Jinja2 template engine — shared across routes and exception handlers.

Provides a module-level ``templates`` instance so route files can import
it directly instead of reaching through ``request.app.state``.  This
matches the pattern shown in the official FastAPI template docs.

Static-file cache-busting is handled via a context processor that injects
``static_url`` into every template render.
"""

import hashlib
from pathlib import Path
from typing import Any, cast

from fastapi import Request
from fastapi.templating import Jinja2Templates

from learn_to_cloud.core.config import get_web_settings
from learn_to_cloud.core.session_cookies import csrf_token
from learn_to_cloud.rendering.analytics_chart import build_daily_traffic_chart
from learn_to_cloud.rendering.markdown import render_md
from learn_to_cloud.rendering.page_content import COMMUNITY_LINKS, DISCUSSIONS_URL

_templates_dir = Path(__file__).resolve().parent.parent / "templates"
_static_dir = Path(__file__).resolve().parent.parent / "static"

# path -> (mtime, size, short content hash)
_static_hashes: dict[str, tuple[float, int, str]] = {}


def _static_file_hash(file_path: Path) -> tuple[float, int, str]:
    stat = file_path.stat()
    digest = hashlib.md5(file_path.read_bytes(), usedforsecurity=False).hexdigest()[:8]
    return stat.st_mtime, stat.st_size, digest


def _build_static_file_hashes(
    static_dir: Path,
) -> dict[str, tuple[float, int, str]]:
    """Compute short content hashes for static files (cache-busting)."""
    hashes: dict[str, tuple[float, int, str]] = {}
    if not static_dir.exists():
        return hashes
    for file_path in static_dir.rglob("*"):
        if file_path.is_file():
            rel = file_path.relative_to(static_dir).as_posix()
            hashes[rel] = _static_file_hash(file_path)
    return hashes


def static_url(path: str) -> str:
    """Return a cache-busted static URL, e.g. /static/css/styles.css?v=a1b2c3d4.

    The cached hash is revalidated against the file's mtime and size, so a
    long-running dev server busts the cache when static files change
    instead of keeping browsers on a stale ?v= URL.
    """
    file_path = _static_dir / path
    try:
        stat = file_path.stat()
    except OSError:
        stat = None
    entry = _static_hashes.get(path)
    if stat is not None and (
        entry is None or entry[0] != stat.st_mtime or entry[1] != stat.st_size
    ):
        entry = _static_file_hash(file_path)
        _static_hashes[path] = entry
    if entry is not None:
        return f"/static/{path}?v={entry[2]}"
    return f"/static/{path}"


def _static_url_context(request: Request) -> dict[str, object]:
    """Context processor that injects ``static_url`` into every template."""
    return {"static_url": static_url, "logout_all_csrf": csrf_token(request)}


def _frontend_telemetry_context(_request: Request) -> dict[str, object]:
    """Inject browser telemetry config when frontend telemetry is enabled."""
    settings = get_web_settings()
    conn_str = settings.frontend_telemetry.applicationinsights_connection_string
    if not conn_str:
        return {"frontend_telemetry": None}

    return {
        "frontend_telemetry": {
            "connection_string": conn_str,
            "sampling_percentage": settings.frontend_telemetry.sampling_percentage,
        }
    }


# Populate hashes at import time
if _static_dir.exists():
    _static_hashes.update(_build_static_file_hashes(_static_dir))

templates = Jinja2Templates(
    directory=str(_templates_dir),
    context_processors=[_static_url_context, _frontend_telemetry_context],
)
templates.env.filters["md"] = render_md
template_globals = cast("dict[str, Any]", templates.env.globals)
template_globals["community_links"] = COMMUNITY_LINKS
template_globals["discussions_url"] = DISCUSSIONS_URL
template_globals["build_daily_traffic_chart"] = build_daily_traffic_chart
