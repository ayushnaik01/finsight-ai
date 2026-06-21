"""Pydantic request/response models — the public API contract.

These mirror the TypeScript types in ``frontend/src/lib/types.ts``. Keep the two
in sync when changing a shape.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ════════════════════════════════════════════════════════════════════════════
#  Health
# ════════════════════════════════════════════════════════════════════════════
class HealthResponse(BaseModel):
    status: str = "ok"
    app: str
    environment: str
    version: str
    groq: bool = Field(description="Whether a Groq API key is configured")
    supabase: bool = Field(description="Whether Supabase is configured")


# ════════════════════════════════════════════════════════════════════════════
#  Companies / market data
# ════════════════════════════════════════════════════════════════════════════
class CompanyMetrics(BaseModel):
    """A snapshot of company fundamentals. Any field may be ``None`` when the
    upstream data source does not provide it."""

    market_cap: Optional[float] = None
    revenue: Optional[float] = None
    net_income: Optional[float] = None
    total_debt: Optional[float] = None
    roe: Optional[float] = None              # return on equity (%)
    roce: Optional[float] = None             # return on capital employed (%)
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    current_price: Optional[float] = None
    previous_close: Optional[float] = None
    day_change_pct: Optional[float] = None
    week52_high: Optional[float] = None
    week52_low: Optional[float] = None
    dividend_yield: Optional[float] = None   # (%)
    eps: Optional[float] = None
    profit_margin: Optional[float] = None    # (%)
    operating_margin: Optional[float] = None # (%)
    revenue_growth: Optional[float] = None   # YoY (%)
    debt_to_equity: Optional[float] = None
    beta: Optional[float] = None


class CompanyResponse(BaseModel):
    ticker: str                      # normalized, e.g. "RELIANCE.NS"
    display_ticker: str              # user-facing, e.g. "RELIANCE"
    name: Optional[str] = None
    exchange: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    currency: Optional[str] = None
    website: Optional[str] = None
    summary: Optional[str] = None    # business summary from the data source
    metrics: CompanyMetrics = Field(default_factory=CompanyMetrics)


# ════════════════════════════════════════════════════════════════════════════
#  Research thesis
# ════════════════════════════════════════════════════════════════════════════
class ResearchRequest(BaseModel):
    ticker: str
    save: bool = True                # persist to research_reports


class InvestmentThesis(BaseModel):
    business_overview: str = ""
    bull_case: list[str] = Field(default_factory=list)
    bear_case: list[str] = Field(default_factory=list)
    competitive_position: str = ""
    key_financial_trends: str = ""
    overall_view: str = ""
    stance: str = ""                 # e.g. "Constructive" | "Neutral" | "Cautious"


class ResearchResponse(BaseModel):
    company: CompanyResponse
    thesis: InvestmentThesis
    model: str
    report_id: Optional[str] = None
    generated_at: str


# ════════════════════════════════════════════════════════════════════════════
#  Company comparison
# ════════════════════════════════════════════════════════════════════════════
class CompareRequest(BaseModel):
    ticker_a: str
    ticker_b: str
    save: bool = True


class ComparisonInsight(BaseModel):
    summary: str = ""
    strengths_a: list[str] = Field(default_factory=list)
    weaknesses_a: list[str] = Field(default_factory=list)
    strengths_b: list[str] = Field(default_factory=list)
    weaknesses_b: list[str] = Field(default_factory=list)
    competitive_positioning: str = ""
    verdict: str = ""


class CompareResponse(BaseModel):
    company_a: CompanyResponse
    company_b: CompanyResponse
    insight: ComparisonInsight
    model: str
    report_id: Optional[str] = None
    generated_at: str


# ════════════════════════════════════════════════════════════════════════════
#  Documents
# ════════════════════════════════════════════════════════════════════════════
class DocumentResponse(BaseModel):
    id: str
    ticker: Optional[str] = None
    doc_type: str
    fiscal_year: Optional[str] = None
    file_name: str
    status: str
    num_pages: int = 0
    num_chunks: int = 0
    error: Optional[str] = None
    created_at: Optional[str] = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]


# ════════════════════════════════════════════════════════════════════════════
#  Chat / RAG
# ════════════════════════════════════════════════════════════════════════════
class ChatRequest(BaseModel):
    message: str
    document_id: Optional[str] = None
    session_id: Optional[str] = None
    top_k: Optional[int] = None


class Citation(BaseModel):
    page_number: Optional[int] = None
    chunk_index: int
    snippet: str
    score: Optional[float] = None


class ChatResponse(BaseModel):
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    session_id: Optional[str] = None
    model: str


class ChatSessionSummary(BaseModel):
    id: str
    title: str
    document_id: Optional[str] = None
    ticker: Optional[str] = None
    updated_at: Optional[str] = None


class ChatMessageItem(BaseModel):
    id: str
    role: str
    content: str
    citations: list[Citation] = Field(default_factory=list)
    created_at: Optional[str] = None


class ChatSessionListResponse(BaseModel):
    sessions: list[ChatSessionSummary]


class ChatSessionDetail(BaseModel):
    session: ChatSessionSummary
    messages: list[ChatMessageItem]


# ════════════════════════════════════════════════════════════════════════════
#  Research Diff
# ════════════════════════════════════════════════════════════════════════════
class DiffRequest(BaseModel):
    document_a_id: str               # older, e.g. FY24
    document_b_id: str               # newer, e.g. FY25
    label_a: Optional[str] = None
    label_b: Optional[str] = None
    save: bool = True


class ResearchDiff(BaseModel):
    new_risks: list[str] = Field(default_factory=list)
    removed_risks: list[str] = Field(default_factory=list)
    tone_change: str = ""
    capital_allocation_changes: str = ""
    debt_changes: str = ""
    growth_strategy_changes: str = ""
    key_differences_summary: str = ""


class DiffResponse(BaseModel):
    label_a: str
    label_b: str
    diff: ResearchDiff
    model: str
    report_id: Optional[str] = None
    generated_at: str


# ════════════════════════════════════════════════════════════════════════════
#  Watchlist (bonus)
# ════════════════════════════════════════════════════════════════════════════
class WatchlistAddRequest(BaseModel):
    ticker: str


class WatchlistItem(BaseModel):
    id: str
    ticker: str
    company_name: Optional[str] = None
    created_at: Optional[str] = None


# ════════════════════════════════════════════════════════════════════════════
#  Saved reports / history (bonus)
# ════════════════════════════════════════════════════════════════════════════
class SavedResearchItem(BaseModel):
    id: str
    ticker: str
    company_name: Optional[str] = None
    stance: Optional[str] = None
    created_at: Optional[str] = None


class SavedComparisonItem(BaseModel):
    id: str
    ticker_a: str
    ticker_b: str
    created_at: Optional[str] = None


class SavedDiffItem(BaseModel):
    id: str
    label_a: Optional[str] = None
    label_b: Optional[str] = None
    created_at: Optional[str] = None


# ════════════════════════════════════════════════════════════════════════════
#  Generic
# ════════════════════════════════════════════════════════════════════════════
class MessageResponse(BaseModel):
    message: str
    detail: Optional[Any] = None
