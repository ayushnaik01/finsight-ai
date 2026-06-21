"""Health & readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from .. import __version__
from ..config import Settings, get_settings
from ..models.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        app=settings.app_name,
        environment=settings.environment,
        version=__version__,
        groq=settings.groq_enabled,
        supabase=settings.supabase_enabled,
    )
