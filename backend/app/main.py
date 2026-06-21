"""FinSight AI — FastAPI application entrypoint.

Run locally:
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from . import __version__
from .config import get_settings
from .deps import limiter
from .logging_config import configure_logging, get_logger
from .routers import (
    chat,
    companies,
    compare,
    diff,
    documents,
    health,
    research,
    watchlist,
)

configure_logging()
logger = get_logger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s v%s (env=%s)", settings.app_name, __version__, settings.environment)
    logger.info(
        "Groq configured: %s | Supabase configured: %s | Auth required: %s",
        settings.groq_enabled,
        settings.supabase_enabled,
        settings.auth_required,
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=__version__,
        description=(
            "AI-powered Investment Research Terminal — live market data, AI "
            "investment thesis, RAG over filings, peer comparison, and a "
            "year-over-year research diff engine."
        ),
        lifespan=lifespan,
    )

    # ── CORS ──────────────────────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ── Rate limiting ─────────────────────────────────────────────────────────
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
    app.add_middleware(SlowAPIMiddleware)

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(health.router)
    app.include_router(companies.router)
    app.include_router(research.router)
    app.include_router(documents.router)
    app.include_router(chat.router)
    app.include_router(compare.router)
    app.include_router(diff.router)
    app.include_router(watchlist.router)

    @app.get("/", tags=["health"])
    async def root():
        return {
            "name": settings.app_name,
            "version": __version__,
            "docs": "/docs",
            "health": "/health",
        }

    # ── Catch-all error handler ───────────────────────────────────────────────
    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error. Please try again."},
        )

    return app


app = create_app()
