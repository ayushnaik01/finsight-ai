"""Centralized application configuration.

All settings are read from environment variables (or a local ``.env`` file) via
pydantic-settings, so secrets never live in source. Import the cached singleton
through :func:`get_settings`.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ── App ──────────────────────────────────────────────────────────────────
    app_name: str = "FinSight AI API"
    environment: str = "development"
    log_level: str = "INFO"

    # Comma-separated list of allowed CORS origins.
    cors_origins: str = "http://localhost:3000"

    # ── Groq ─────────────────────────────────────────────────────────────────
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    groq_timeout: int = 60
    groq_max_tokens: int = 2600

    # ── Supabase ─────────────────────────────────────────────────────────────
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_role_key: str = ""
    supabase_jwt_secret: str = ""
    supabase_bucket: str = "documents"

    # ── Auth ─────────────────────────────────────────────────────────────────
    jwt_audience: str = "authenticated"
    # When False, auth is bypassed and a demo user is injected (local testing only).
    auth_required: bool = True

    # ── Embeddings / RAG ─────────────────────────────────────────────────────
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chunk_size: int = 1000          # characters per chunk
    chunk_overlap: int = 150
    rag_top_k: int = 6
    data_dir: str = "data"          # FAISS indices + scratch space

    # ── Uploads ──────────────────────────────────────────────────────────────
    max_upload_mb: int = 25

    # ── Rate limiting ────────────────────────────────────────────────────────
    rate_limit_default: str = "60/minute"
    rate_limit_ai: str = "15/minute"

    # ── Derived helpers ──────────────────────────────────────────────────────
    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def groq_enabled(self) -> bool:
        return bool(self.groq_api_key)

    @property
    def supabase_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key)


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()
