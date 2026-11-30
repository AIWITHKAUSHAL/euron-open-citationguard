"""Application factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from citationguard import __version__
from citationguard.api_keys.router import router as api_keys_router
from citationguard.audit.router import router as audit_router
from citationguard.auth.router import router as auth_router
from citationguard.core.config import Settings, get_settings
from citationguard.core.container import Container
from citationguard.core.db import import_all_models
from citationguard.core.errors import install_error_handlers
from citationguard.core.logs import configure_logging
from citationguard.core.middleware import RequestContextMiddleware
from citationguard.core.tracing import configure_tracing
from citationguard.documents.router import router as documents_router
from citationguard.orgs.router import router as orgs_router
from citationguard.reports.router import router as reports_router
from citationguard.runs.router import router as runs_router
from citationguard.system.router import router as system_router

DESCRIPTION = """
Check whether a document's citations are real and whether the sources they point to
actually support the specific claims attributed to them.

Every endpoint is under `/api/v1`, available to the dashboard with a session cookie and to
automation with an organization API key.
"""


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)
    configure_tracing(settings)
    import_all_models()  # every domain's models, not just whichever routers happen to
    # import them transitively; see worker.py's own call for the bug this prevents.

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.container = container or Container.build(settings)
        try:
            yield
        finally:
            if container is None:
                await app.state.container.close()

    app = FastAPI(
        title="Euron Open CitationGuard",
        version=__version__,
        description=DESCRIPTION,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url=None,
        openapi_url="/openapi.json",
    )
    install_error_handlers(app)
    for router in (
        auth_router,
        orgs_router,
        api_keys_router,
        audit_router,
        documents_router,
        runs_router,
        reports_router,
        system_router,
    ):
        app.include_router(router)

    app.add_middleware(GZipMiddleware, minimum_size=2048)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "authorization",
            "content-type",
            "x-citationguard-csrf",
            "x-request-id",
        ],
        expose_headers=["x-request-id"],
        max_age=600,
    )
    app.add_middleware(RequestContextMiddleware)
    return app
