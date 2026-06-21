"""Supabase access for the backend.

The backend uses the **service-role** key, which bypasses Row Level Security, so
every query in the routers must scope by ``user_id`` explicitly to preserve
ownership guarantees. When Supabase is not configured the helpers degrade
gracefully (return ``None``/no-op) so the market-data and LLM features still work.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from ..config import get_settings
from ..logging_config import get_logger

logger = get_logger(__name__)


@lru_cache
def get_supabase():
    """Return a cached service-role Supabase client, or ``None`` if unconfigured."""
    settings = get_settings()
    if not settings.supabase_enabled:
        logger.warning("Supabase not configured — persistence & storage disabled.")
        return None
    try:
        from supabase import create_client

        return create_client(settings.supabase_url, settings.supabase_service_role_key)
    except Exception as exc:  # pragma: no cover - defensive
        logger.error("Failed to initialize Supabase client: %s", exc)
        return None


# ── Storage helpers ──────────────────────────────────────────────────────────
def upload_pdf(storage_path: str, content: bytes) -> bool:
    client = get_supabase()
    if client is None:
        return False
    bucket = get_settings().supabase_bucket
    try:
        client.storage.from_(bucket).upload(
            path=storage_path,
            file=content,
            file_options={"content-type": "application/pdf", "upsert": "true"},
        )
        return True
    except Exception as exc:
        logger.error("Storage upload failed for %s: %s", storage_path, exc)
        return False


def download_pdf(storage_path: str) -> Optional[bytes]:
    client = get_supabase()
    if client is None:
        return None
    bucket = get_settings().supabase_bucket
    try:
        return client.storage.from_(bucket).download(storage_path)
    except Exception as exc:
        logger.error("Storage download failed for %s: %s", storage_path, exc)
        return None


def remove_pdf(storage_path: str) -> None:
    client = get_supabase()
    if client is None:
        return
    bucket = get_settings().supabase_bucket
    try:
        client.storage.from_(bucket).remove([storage_path])
    except Exception as exc:
        logger.warning("Storage remove failed for %s: %s", storage_path, exc)
