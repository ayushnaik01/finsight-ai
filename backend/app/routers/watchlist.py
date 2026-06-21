"""Watchlist (bonus feature)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..deps import CurrentUser, get_current_user
from ..logging_config import get_logger
from ..models.schemas import MessageResponse, WatchlistAddRequest, WatchlistItem
from ..services.supabase_client import get_supabase
from ..utils.tickers import display_from_symbol, normalize_input

logger = get_logger(__name__)
router = APIRouter(prefix="/watchlist", tags=["watchlist"])


def _require_supabase():
    client = get_supabase()
    if client is None:
        raise HTTPException(status_code=503, detail="Watchlist requires Supabase to be configured.")
    return client


@router.get("", response_model=list[WatchlistItem])
async def list_watchlist(user: CurrentUser = Depends(get_current_user)) -> list[WatchlistItem]:
    client = _require_supabase()
    res = (
        client.table("watchlist")
        .select("id,ticker,company_name,created_at")
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )
    return [WatchlistItem(**r) for r in (res.data or [])]


@router.post("", response_model=WatchlistItem)
async def add_watchlist(
    body: WatchlistAddRequest, user: CurrentUser = Depends(get_current_user)
) -> WatchlistItem:
    client = _require_supabase()
    raw = normalize_input(body.ticker)
    if not raw:
        raise HTTPException(status_code=400, detail="Ticker is required.")
    display = display_from_symbol(raw)

    name = None
    try:
        c = client.table("companies").select("name").eq("display_ticker", display).limit(1).execute()
        if c.data:
            name = c.data[0].get("name")
    except Exception:
        pass

    try:
        res = (
            client.table("watchlist")
            .upsert(
                {"user_id": user.id, "ticker": display, "company_name": name},
                on_conflict="user_id,ticker",
            )
            .execute()
        )
        row = res.data[0]
    except Exception:
        logger.exception("Failed to add to watchlist")
        raise HTTPException(status_code=500, detail="Failed to add to watchlist.")
    return WatchlistItem(
        id=row["id"], ticker=row["ticker"], company_name=row.get("company_name"), created_at=row.get("created_at")
    )


@router.delete("/{ticker}", response_model=MessageResponse)
async def remove_watchlist(
    ticker: str, user: CurrentUser = Depends(get_current_user)
) -> MessageResponse:
    client = _require_supabase()
    display = display_from_symbol(normalize_input(ticker))
    client.table("watchlist").delete().eq("user_id", user.id).eq("ticker", display).execute()
    return MessageResponse(message="Removed from watchlist.")
