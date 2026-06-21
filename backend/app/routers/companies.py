"""Company / market-data endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path

from ..deps import CurrentUser, get_current_user
from ..logging_config import get_logger
from ..models.schemas import CompanyResponse
from ..services import market_data
from ..services.supabase_client import get_supabase

logger = get_logger(__name__)
router = APIRouter(prefix="/companies", tags=["companies"])


def _persist(resp: CompanyResponse) -> None:
    """Cache the snapshot in the shared `companies` table (best-effort)."""
    client = get_supabase()
    if client is None:
        return
    try:
        client.table("companies").upsert(
            {
                "ticker": resp.ticker,
                "display_ticker": resp.display_ticker,
                "name": resp.name,
                "exchange": resp.exchange,
                "sector": resp.sector,
                "industry": resp.industry,
                "currency": resp.currency,
                "metrics": resp.metrics.model_dump(),
            }
        ).execute()
    except Exception as exc:
        logger.warning("Failed to cache company %s: %s", resp.ticker, exc)


@router.get("/{ticker}", response_model=CompanyResponse)
async def get_company(
    ticker: str = Path(..., description="Stock ticker, e.g. RELIANCE, INFY, AAPL"),
    user: CurrentUser = Depends(get_current_user),
) -> CompanyResponse:
    """Resolve a ticker and return live fundamentals."""
    try:
        resp = market_data.fetch_company(ticker)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except Exception:
        logger.exception("Market data fetch failed for %s", ticker)
        raise HTTPException(status_code=502, detail="Failed to fetch market data upstream.")
    _persist(resp)
    return resp
