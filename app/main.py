"""ASGI entrypoint for the Aether Pay backend.

Bootstraps the Aether ``Application``, wraps it in ``ASGIAdapter`` (so any ASGI
server like Uvicorn can run it), mounts global middleware, and exposes OpenAPI
documentation at ``/docs``, ``/redoc``, and ``/openapi.json``.
"""

from __future__ import annotations

from pathlib import Path

from aether import Application
from aether_config import load_and_verify_project
from aether_http import (
    ASGIAdapter,
    CORSMiddleware,
    RequestIdMiddleware,
    SecurityHeadersMiddleware,
)

from app.app_module import create_app_module

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "aether.config.json"


def build_app(*, dsn: str | None = None, verify_manifest: bool = True) -> ASGIAdapter:
    """Create the configured ASGI application with middleware and OpenAPI."""
    db_dsn = dsn or "aether_pay.db"
    # Validate aether.config.json + aether.lock hashes on startup when enabled.
    if verify_manifest and CONFIG_PATH.is_file():
        project = load_and_verify_project(CONFIG_PATH, require_lock=True)
        title = project.application
        version = "0.1.0"
    else:
        title = "aether-pay"
        version = "0.1.0"

    application = Application.create(
        create_app_module(dsn=db_dsn),
        title=title,
        version=version,
    )
    # global_prefix="/api" mounts every controller route under /api/...
    adapter = ASGIAdapter(
        application,
        title="Aether Pay API",
        version=version,
        description="Modular payment backend built with aether-framework.",
        global_prefix="/api",
    )
    # Middleware executes around every HTTP request in registration order.
    adapter.use(RequestIdMiddleware())
    adapter.use(SecurityHeadersMiddleware())
    adapter.use(CORSMiddleware())
    return adapter


app = build_app()
