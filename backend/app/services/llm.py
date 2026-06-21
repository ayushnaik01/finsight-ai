"""Groq LLM client wrapper.

Provides JSON and text completion helpers with retry/backoff on transient errors
and robust JSON extraction. The Groq SDK is imported lazily so the app boots even
when the package or key is absent (the relevant endpoints then return 503).
"""

from __future__ import annotations

import json
from typing import Any, Optional

from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from ..config import get_settings
from ..logging_config import get_logger

logger = get_logger(__name__)


class LLMError(RuntimeError):
    """A recoverable error talking to the LLM."""


class LLMNotConfigured(LLMError):
    """No Groq API key configured."""


_client = None


def _get_client():
    global _client
    if _client is not None:
        return _client
    settings = get_settings()
    if not settings.groq_api_key:
        raise LLMNotConfigured("GROQ_API_KEY is not configured on the server.")
    from groq import Groq  # lazy import

    _client = Groq(api_key=settings.groq_api_key, timeout=settings.groq_timeout)
    return _client


def model_name() -> str:
    return get_settings().groq_model


# ── retry policy ─────────────────────────────────────────────────────────────
def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, LLMNotConfigured):
        return False
    code = getattr(exc, "status_code", None)
    if code is not None:
        return code in (408, 409, 429) or code >= 500
    name = type(exc).__name__.lower()
    return any(k in name for k in ("connection", "timeout", "ratelimit", "internalserver"))


@retry(
    reraise=True,
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception(_is_retryable),
)
def _create(messages: list[dict], temperature: float, max_tokens: Optional[int], json_mode: bool):
    client = _get_client()
    settings = get_settings()
    kwargs: dict[str, Any] = {
        "model": settings.groq_model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens or settings.groq_max_tokens,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    return client.chat.completions.create(**kwargs)


# ── JSON parsing ─────────────────────────────────────────────────────────────
def _parse_json(text: str) -> dict:
    text = (text or "").strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    # Fallback: extract the outermost {...} block.
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except Exception:
            pass
    raise LLMError("Model did not return valid JSON.")


# ── public API ───────────────────────────────────────────────────────────────
def chat_json(system: str, user: str, temperature: float = 0.3, max_tokens: Optional[int] = None) -> dict:
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    try:
        resp = _create(messages, temperature, max_tokens, json_mode=True)
    except LLMNotConfigured:
        raise
    except Exception as exc:
        raise LLMError(f"LLM request failed: {exc}") from exc
    content = resp.choices[0].message.content or ""
    return _parse_json(content)


def chat_text(system: str, user: str, temperature: float = 0.3, max_tokens: Optional[int] = None) -> str:
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
    try:
        resp = _create(messages, temperature, max_tokens, json_mode=False)
    except LLMNotConfigured:
        raise
    except Exception as exc:
        raise LLMError(f"LLM request failed: {exc}") from exc
    return (resp.choices[0].message.content or "").strip()
