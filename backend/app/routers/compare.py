"""AI company comparison (Feature 6)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from ..config import get_settings
from ..deps import CurrentUser, get_current_user, limiter
from ..logging_config import get_logger
from ..models.schemas import (
    CompanyResponse,
    CompareRequest,
    CompareResponse,
    ComparisonInsight,
    MessageResponse,
    SavedComparisonItem,
)
from ..services import llm, market_data, prompts
from ..services.llm import LLMError, LLMNotConfigured
from ..services.supabase_client import get_supabase
from ..utils.coerce import as_str, as_str_list

logger = get_logger(__name__)
router = APIRouter(prefix="/compare", tags=["compare"])
settings = get_settings()


def _build_insight(d: dict) -> ComparisonInsight:
    return ComparisonInsight(
        summary=as_str(d.get("summary")),
        strengths_a=as_str_list(d.get("strengths_a")),
        weaknesses_a=as_str_list(d.get("weaknesses_a")),
        strengths_b=as_str_list(d.get("strengths_b")),
        weaknesses_b=as_str_list(d.get("weaknesses_b")),
        competitive_positioning=as_str(d.get("competitive_positioning")),
        verdict=as_str(d.get("verdict")),
    )


def _persist(user: CurrentUser, a, b, insight: ComparisonInsight) -> Optional[str]:
    client = get_supabase()
    if client is None:
        return None
    try:
        res = (
            client.table("comparison_reports")
            .insert(
                {
                    "user_id": user.id,
                    "ticker_a": a.display_ticker,
                    "ticker_b": b.display_ticker,
                    "payload": {
                        "company_a": a.model_dump(),
                        "company_b": b.model_dump(),
                        "insight": insight.model_dump(),
                    },
                    "model": llm.model_name(),
                }
            )
            .execute()
        )
        return res.data[0]["id"] if res.data else None
    except Exception as exc:
        logger.warning("Failed to save comparison report: %s", exc)
        return None


@router.post("", response_model=CompareResponse)
@limiter.limit(settings.rate_limit_ai)
async def compare_companies(
    request: Request,
    body: CompareRequest,
    user: CurrentUser = Depends(get_current_user),
) -> CompareResponse:
    """Compare two companies head-to-head with an AI-generated summary."""
    try:
        company_a = market_data.fetch_company(body.ticker_a)
        company_b = market_data.fetch_company(body.ticker_b)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception:
        logger.exception("Market data fetch failed during comparison")
        raise HTTPException(status_code=502, detail="Failed to fetch market data upstream.")

    try:
        raw = llm.chat_json(prompts.COMPARE_SYSTEM, prompts.compare_user_prompt(company_a, company_b))
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMError as exc:
        logger.error("Comparison generation failed: %s", exc)
        raise HTTPException(status_code=502, detail="AI comparison failed. Please retry.")

    insight = _build_insight(raw)
    report_id = _persist(user, company_a, company_b, insight) if body.save else None

    return CompareResponse(
        company_a=company_a,
        company_b=company_b,
        insight=insight,
        model=llm.model_name(),
        report_id=report_id,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


# ── Saved comparisons / history (bonus) ──────────────────────────────────────
def _require_supabase():
    client = get_supabase()
    if client is None:
        raise HTTPException(status_code=503, detail="Saved comparisons require Supabase to be configured.")
    return client


@router.get("", response_model=list[SavedComparisonItem])
async def list_comparisons(user: CurrentUser = Depends(get_current_user)) -> list[SavedComparisonItem]:
    client = _require_supabase()
    res = (
        client.table("comparison_reports")
        .select("id,ticker_a,ticker_b,created_at")
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )
    return [SavedComparisonItem(**r) for r in (res.data or [])]


@router.get("/{report_id}", response_model=CompareResponse)
async def get_comparison(report_id: str, user: CurrentUser = Depends(get_current_user)) -> CompareResponse:
    client = _require_supabase()
    res = (
        client.table("comparison_reports")
        .select("*")
        .eq("id", report_id)
        .eq("user_id", user.id)
        .limit(1)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail="Comparison not found.")
    row = res.data[0]
    payload = row.get("payload") or {}
    try:
        company_a = CompanyResponse.model_validate(payload.get("company_a") or {})
        company_b = CompanyResponse.model_validate(payload.get("company_b") or {})
    except Exception:
        raise HTTPException(status_code=500, detail="Stored comparison is malformed.")
    return CompareResponse(
        company_a=company_a,
        company_b=company_b,
        insight=ComparisonInsight(**(payload.get("insight") or {})),
        model=row.get("model") or "",
        report_id=row.get("id"),
        generated_at=row.get("created_at") or "",
    )


@router.delete("/{report_id}", response_model=MessageResponse)
async def delete_comparison(report_id: str, user: CurrentUser = Depends(get_current_user)) -> MessageResponse:
    client = _require_supabase()
    client.table("comparison_reports").delete().eq("id", report_id).eq("user_id", user.id).execute()
    return MessageResponse(message="Comparison deleted.")
