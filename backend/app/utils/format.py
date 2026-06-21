"""Human-readable formatting of financial figures for LLM prompts."""

from __future__ import annotations

from typing import Optional

from ..models.schemas import CompanyResponse


def fmt_money(v: Optional[float], currency: Optional[str]) -> str:
    if v is None:
        return "N/A"
    cur = (currency or "").upper()
    if cur == "INR":  # Indian convention: crore / lakh crore
        cr = v / 1e7
        return f"{cr / 1e5:,.2f} Lakh Cr" if abs(cr) >= 1e5 else f"{cr:,.0f} Cr"
    a = abs(v)
    if a >= 1e12:
        return f"{v / 1e12:,.2f}T"
    if a >= 1e9:
        return f"{v / 1e9:,.2f}B"
    if a >= 1e6:
        return f"{v / 1e6:,.2f}M"
    return f"{v:,.2f}"


def fmt_pct(v: Optional[float]) -> str:
    return "N/A" if v is None else f"{v:.2f}%"


def fmt_num(v: Optional[float]) -> str:
    return "N/A" if v is None else f"{v:,.2f}"


def metrics_block(c: CompanyResponse) -> str:
    """Render a company's fundamentals as a labeled block for prompt context."""
    m = c.metrics
    cur = c.currency
    rows = [
        f"Currency: {cur or 'N/A'}",
        f"Current Price: {fmt_num(m.current_price)}",
        f"Market Cap: {fmt_money(m.market_cap, cur)}",
        f"Revenue (TTM): {fmt_money(m.revenue, cur)}",
        f"Net Income (TTM): {fmt_money(m.net_income, cur)}",
        f"Total Debt: {fmt_money(m.total_debt, cur)}",
        f"ROE: {fmt_pct(m.roe)}",
        f"ROCE: {fmt_pct(m.roce)}",
        f"Profit Margin: {fmt_pct(m.profit_margin)}",
        f"Operating Margin: {fmt_pct(m.operating_margin)}",
        f"Revenue Growth (YoY): {fmt_pct(m.revenue_growth)}",
        f"P/E: {fmt_num(m.pe_ratio)}",
        f"P/B: {fmt_num(m.pb_ratio)}",
        f"EPS: {fmt_num(m.eps)}",
        f"Debt/Equity: {fmt_num(m.debt_to_equity)}",
        f"Dividend Yield: {fmt_pct(m.dividend_yield)}",
        f"52W High / Low: {fmt_num(m.week52_high)} / {fmt_num(m.week52_low)}",
        f"Beta: {fmt_num(m.beta)}",
    ]
    return "\n".join(rows)
