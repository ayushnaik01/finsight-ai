"""AI investment thesis generation (Feature 2)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from ..config import get_settings
from ..deps import CurrentUser, get_current_user, limiter
from ..logging_config import get_logger
from ..models.schemas import InvestmentThesis, ResearchRequest, ResearchResponse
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
