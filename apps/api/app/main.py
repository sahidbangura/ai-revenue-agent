"""Application factory."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import __version__
from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import CorrelationIdMiddleware, RequestSizeLimitMiddleware


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure FastAPI application."""
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)

    app = FastAPI(
        title="Revenue Agent Platform API",
        version=__version__,
        docs_url="/docs" if app_settings.is_development else None,
        redoc_url="/redoc" if app_settings.is_development else None,
        openapi_url="/api/v1/openapi.json",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=[app_settings.correlation_id_header],
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=app_settings.trusted_host_list,
    )

    app.add_middleware(
        CorrelationIdMiddleware,
        header_name=app_settings.correlation_id_header,
    )
    app.add_middleware(
        RequestSizeLimitMiddleware,
        max_body_bytes=app_settings.max_request_body_bytes,
    )

    register_exception_handlers(app)
    app.include_router(api_router)

    @app.on_event("startup")
    async def log_startup() -> None:
        logging.getLogger(__name__).info(
            "Starting %s (%s)", app_settings.app_name, app_settings.app_env
        )

    return app


app = create_app()
