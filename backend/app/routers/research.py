"""AI investment thesis generation (Feature 2)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from ..config import get_settings
from ..deps import CurrentUser, get_current_user, limiter
from ..logging_config import get_logger
from ..models.schemas import (
    CompanyResponse,
    InvestmentThesis,
    MessageResponse,
    ResearchRequest,
    ResearchResponse,
    SavedResearchItem,
)
from ..services import llm, market_data, prompts
from ..services.llm import LLMError, LLMNotConfigured
from ..services.supabase_client import get_supabase
from ..utils.coerce import as_str, as_str_list

logger = get_logger(__name__)
router = APIRouter(prefix="/research", tags=["research"])
settings = get_settings()


def _build_thesis(d: dict) -> InvestmentThesis:
    return InvestmentThesis(
        business_overview=as_str(d.get("business_overview")),
        bull_case=as_str_list(d.get("bull_case")),
        bear_case=as_str_list(d.get("bear_case")),
        competitive_position=as_str(d.get("competitive_position")),
        key_financial_trends=as_str(d.get("key_financial_trends")),
        overall_view=as_str(d.get("overall_view")),
        stance=as_str(d.get("stance")) or "Neutral",
    )


def _persist(user: CurrentUser, company, thesis: InvestmentThesis) -> Optional[str]:
    client = get_supabase()
    if client is None:
        return None
    try:
        res = (
            client.table("research_reports")
            .insert(
                {
                    "user_id": user.id,
                    "ticker": company.display_ticker,
                    "company_name": company.name,
                    "thesis": thesis.model_dump(),
                    "metrics_snapshot": company.model_dump(),
                    "model": llm.model_name(),
                }
            )
            .execute()
        )
        return res.data[0]["id"] if res.data else None
    except Exception as exc:
        logger.warning("Failed to save research report: %s", exc)
        return None


@router.post("", response_model=ResearchResponse)
@limiter.limit(settings.rate_limit_ai)
async def generate_research(
    request: Request,
    body: ResearchRequest,
    user: CurrentUser = Depends(get_current_user),
) -> ResearchResponse:
    """Generate an institutional-style investment thesis for a ticker."""
    try:
        company = market_data.fetch_company(body.ticker)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception:
        logger.exception("Market data fetch failed for %s", body.ticker)
        raise HTTPException(status_code=502, detail="Failed to fetch market data upstream.")

    try:
        raw = llm.chat_json(prompts.THESIS_SYSTEM, prompts.thesis_user_prompt(company))
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMError as exc:
        logger.error("Thesis generation failed for %s: %s", body.ticker, exc)
        raise HTTPException(status_code=502, detail="AI thesis generation failed. Please retry.")

    thesis = _build_thesis(raw)
    report_id = _persist(user, company, thesis) if body.save else None

    return ResearchResponse(
        company=company,
        thesis=thesis,
        model=llm.model_name(),
        report_id=report_id,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


# ── Saved reports / history (bonus) ──────────────────────────────────────────
def _require_supabase():
    client = get_supabase()
    if client is None:
        raise HTTPException(status_code=503, detail="Saved reports require Supabase to be configured.")
    return client


def _row_to_response(row: dict) -> ResearchResponse:
    snapshot = row.get("metrics_snapshot") or {}
    try:
        company = CompanyResponse.model_validate(snapshot)
    except Exception:
        company = CompanyResponse(
            ticker=row.get("ticker", ""),
            display_ticker=row.get("ticker", ""),
            name=row.get("company_name"),
        )
    return ResearchResponse(
        company=company,
        thesis=InvestmentThesis(**(row.get("thesis") or {})),
        model=row.get("model") or "",
        report_id=row.get("id"),
        generated_at=row.get("created_at") or "",
    )


@router.get("", response_model=list[SavedResearchItem])
async def list_research(user: CurrentUser = Depends(get_current_user)) -> list[SavedResearchItem]:
    client = _require_supabase()
    res = (
        client.table("research_reports")
        .select("id,ticker,company_name,thesis,created_at")
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )
    return [
        SavedResearchItem(
            id=r["id"],
            ticker=r.get("ticker", ""),
            company_name=r.get("company_name"),
            stance=(r.get("thesis") or {}).get("stance"),
            created_at=r.get("created_at"),
        )
        for r in (res.data or [])
    ]


@router.get("/{report_id}", response_model=ResearchResponse)
async def get_research(report_id: str, user: CurrentUser = Depends(get_current_user)) -> ResearchResponse:
    client = _require_supabase()
    res = (
        client.table("research_reports")
        .select("*")
        .eq("id", report_id)
        .eq("user_id", user.id)
        .limit(1)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail="Report not found.")
    return _row_to_response(res.data[0])


@router.delete("/{report_id}", response_model=MessageResponse)
async def delete_research(report_id: str, user: CurrentUser = Depends(get_current_user)) -> MessageResponse:
    client = _require_supabase()
    client.table("research_reports").delete().eq("id", report_id).eq("user_id", user.id).execute()
    return MessageResponse(message="Report deleted.")
