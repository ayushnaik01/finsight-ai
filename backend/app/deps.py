"""Shared FastAPI dependencies: authentication + rate limiting.

Auth strategy
-------------
Supabase issues a JWT to the frontend on login. The frontend sends it as a
``Bearer`` token. We verify it two ways, in order:

1. **Local HS256** using ``SUPABASE_JWT_SECRET`` — fast, no network call. This is
   the default for Supabase projects using the shared JWT secret.
2. **API fallback** — call Supabase ``/auth/v1/user`` with the token. This works
   regardless of the signing algorithm (e.g. projects on asymmetric keys) and is
   cached briefly to avoid per-request latency.

Set ``AUTH_REQUIRED=false`` to bypass auth for local API-only testing.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

import httpx
import jwt
from fastapi import Depends, Header, HTTPException, Request, status
from slowapi import Limiter
from slowapi.util import get_remote_address

from .config import Settings, get_settings
from .logging_config import get_logger

logger = get_logger(__name__)


@dataclass
class CurrentUser:
    id: str
    email: Optional[str] = None
    token: Optional[str] = None


# ── Token verification ───────────────────────────────────────────────────────
_user_cache: dict[str, tuple[float, CurrentUser]] = {}
_CACHE_TTL = 300  # seconds


def _verify_local(token: str, settings: Settings) -> Optional[CurrentUser]:
    if not settings.supabase_jwt_secret:
        return None
    try:
        payload = jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            audience=settings.jwt_audience,
            options={"verify_aud": True},
        )
    except jwt.PyJWTError as exc:
        logger.debug("Local JWT verification failed: %s", exc)
        return None
    sub = payload.get("sub")
    if not sub:
        return None
    return CurrentUser(id=sub, email=payload.get("email"), token=token)


async def _verify_via_api(token: str, settings: Settings) -> Optional[CurrentUser]:
    if not settings.supabase_url:
        return None

    now = time.time()
    cached = _user_cache.get(token)
    if cached and cached[0] > now:
        return cached[1]

    url = f"{settings.supabase_url}/auth/v1/user"
    headers = {"Authorization": f"Bearer {token}", "apikey": settings.supabase_anon_key}
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url, headers=headers)
        if resp.status_code != 200:
            logger.debug("Supabase /user returned %s", resp.status_code)
            return None
        data = resp.json()
        user = CurrentUser(id=data["id"], email=data.get("email"), token=token)
        _user_cache[token] = (now + _CACHE_TTL, user)
        return user
    except Exception as exc:
        logger.warning("Supabase token verification request failed: %s", exc)
        return None


async def get_current_user(
    authorization: Optional[str] = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    """Resolve the authenticated user from the ``Authorization`` header."""
    if not settings.auth_required:
        return CurrentUser(id="00000000-0000-0000-0000-000000000000", email="demo@finsight.ai")

    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.split(" ", 1)[1].strip()
    user = _verify_local(token, settings) or await _verify_via_api(token, settings)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


# ── Rate limiting ────────────────────────────────────────────────────────────
def _rate_limit_key(request: Request) -> str:
    """Key limits on the authenticated user when possible, else the client IP."""
    auth = request.headers.get("authorization")
    if auth and auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(token, options={"verify_signature": False})
            sub = payload.get("sub")
            if sub:
                return f"user:{sub}"
        except jwt.PyJWTError:
            pass
    return get_remote_address(request)


_settings = get_settings()
limiter = Limiter(key_func=_rate_limit_key, default_limits=[_settings.rate_limit_default])
