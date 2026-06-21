"""Market data via Yahoo Finance (yfinance).

Resolves a user-entered ticker to a Yahoo symbol, fetches fundamentals, and maps
them onto :class:`CompanyMetrics`. All numeric access is defensive: Yahoo fields
are frequently missing or NaN, so every value is coerced and may be ``None``.
Results are cached in-memory for a short TTL to avoid hammering the upstream and
to stay friendly to its rate limits.
"""

from __future__ import annotations

import math
import time
from typing import Any, Optional

from ..config import get_settings
from ..logging_config import get_logger
from ..models.schemas import CompanyMetrics, CompanyResponse
from ..utils.tickers import candidate_symbols, display_from_symbol, normalize_input

logger = get_logger(__name__)

_cache: dict[str, tuple[float, CompanyResponse]] = {}
_TTL = 600  # seconds


# ── numeric coercion helpers ────────────────────────────────────────────────
def _f(value: Any) -> Optional[float]:
    """Coerce to a clean float, dropping None/NaN/inf."""
    if value is None:
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    return v


def _pct(value: Any) -> Optional[float]:
    """Convert a decimal ratio (0.18) to a percentage (18.0)."""
    v = _f(value)
    return None if v is None else round(v * 100, 2)


def _norm_yield(value: Any) -> Optional[float]:
    """Normalize dividend yield, which yfinance returns as either a fraction
    (0.012) or a percentage (1.2) depending on version."""
    v = _f(value)
    if v is None:
        return None
    return round(v * 100, 2) if 0 < v < 1 else round(v, 2)


def _fast_attr(fast: Any, name: str) -> Optional[float]:
    """Safely read a yfinance fast_info attribute (access can raise)."""
    try:
        return _f(getattr(fast, name))
    except Exception:
        return None


def _compute_roce(ticker: Any) -> Optional[float]:
    """ROCE = EBIT / (Total Assets - Current Liabilities). Best-effort from the
    annual statements; returns None if the needed lines are unavailable."""
    try:
        fin = ticker.financials
        bs = ticker.balance_sheet
        if fin is None or bs is None or getattr(fin, "empty", True) or getattr(bs, "empty", True):
            return None

        def row(df, *names):
            for n in names:
                if n in df.index:
                    val = _f(df.loc[n].iloc[0])
                    if val is not None:
                        return val
            return None

        ebit = row(fin, "EBIT", "Operating Income", "OperatingIncome", "Ebit")
        total_assets = row(bs, "Total Assets", "TotalAssets")
        current_liab = row(
            bs, "Current Liabilities", "Total Current Liabilities", "CurrentLiabilities"
        )
        if ebit is None or total_assets is None or current_liab is None:
            return None
        capital_employed = total_assets - current_liab
        if capital_employed <= 0:
            return None
        return round(ebit / capital_employed * 100, 2)
    except Exception as exc:
        logger.debug("ROCE computation failed: %s", exc)
        return None


def _build_metrics(info: dict, fast: Any, ticker: Any) -> CompanyMetrics:
    current = (
        _f(info.get("currentPrice"))
        or _fast_attr(fast, "last_price")
        or _f(info.get("regularMarketPrice"))
    )
    prev = _f(info.get("previousClose")) or _fast_attr(fast, "previous_close")
    day_change = None
    if current is not None and prev not in (None, 0):
        day_change = round((current - prev) / prev * 100, 2)

    de = _f(info.get("debtToEquity"))  # yfinance reports this in percentage points
    de_ratio = round(de / 100, 2) if de is not None else None

    return CompanyMetrics(
        market_cap=_f(info.get("marketCap")) or _fast_attr(fast, "market_cap"),
        revenue=_f(info.get("totalRevenue")),
        net_income=_f(info.get("netIncomeToCommon")),
        total_debt=_f(info.get("totalDebt")),
        roe=_pct(info.get("returnOnEquity")),
        roce=_compute_roce(ticker),
        pe_ratio=_f(info.get("trailingPE")),
        pb_ratio=_f(info.get("priceToBook")),
        current_price=current,
        previous_close=prev,
        day_change_pct=day_change,
        week52_high=_f(info.get("fiftyTwoWeekHigh")) or _fast_attr(fast, "year_high"),
        week52_low=_f(info.get("fiftyTwoWeekLow")) or _fast_attr(fast, "year_low"),
        dividend_yield=_norm_yield(info.get("dividendYield")),
        eps=_f(info.get("trailingEps")),
        profit_margin=_pct(info.get("profitMargins")),
        operating_margin=_pct(info.get("operatingMargins")),
        revenue_growth=_pct(info.get("revenueGrowth")),
        debt_to_equity=de_ratio,
        beta=_f(info.get("beta")),
    )


def _looks_valid(info: dict, fast: Any) -> bool:
    info = info or {}
    if _f(info.get("marketCap")) or _f(info.get("currentPrice")) or _f(info.get("regularMarketPrice")):
        return True
    return bool(_fast_attr(fast, "last_price") or _fast_attr(fast, "market_cap"))


def fetch_company(raw: str, use_cache: bool = True) -> CompanyResponse:
    """Fetch a company snapshot. Raises ``ValueError`` if nothing resolves."""
    key = normalize_input(raw)
    if not key:
        raise ValueError("Ticker is required.")

    if use_cache:
        hit = _cache.get(key)
        if hit and hit[0] > time.time():
            return hit[1]

    import yfinance as yf  # lazy import keeps app boot light

    for symbol in candidate_symbols(key):
        try:
            t = yf.Ticker(symbol)
            try:
                fast = t.fast_info
            except Exception:
                fast = None
            try:
                info = t.info or {}
            except Exception:
                info = {}

            if not _looks_valid(info, fast):
                continue

            resp = CompanyResponse(
                ticker=symbol.upper(),
                display_ticker=display_from_symbol(symbol),
                name=info.get("longName") or info.get("shortName") or display_from_symbol(symbol),
                exchange=info.get("exchange"),
                sector=info.get("sector"),
                industry=info.get("industry"),
                currency=info.get("currency"),
                website=info.get("website"),
                summary=info.get("longBusinessSummary"),
                metrics=_build_metrics(info, fast, t),
            )
            _cache[key] = (time.time() + _TTL, resp)
            return resp
        except Exception as exc:
            logger.debug("Fetch attempt failed for %s: %s", symbol, exc)
            continue

    raise ValueError(
        f"Could not find market data for '{raw}'. "
        f"Try an exchange suffix, e.g. {key}.NS (NSE) or {key}.BO (BSE)."
    )
