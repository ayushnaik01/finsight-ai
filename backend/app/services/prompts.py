"""LLM prompt library.

System prompts establish an institutional equity-research voice and force strict,
JSON-only, evidence-grounded output. User-prompt builders inject the concrete
company/document context. Keeping all prompts here makes the AI behavior auditable
and easy to tune.
"""

from __future__ import annotations

from ..models.schemas import CompanyResponse
from ..utils.format import metrics_block

_NOT_ADVICE = "This is educational research output, not investment advice."


def _summary(c: CompanyResponse, limit: int = 1400) -> str:
    s = (c.summary or "").strip()
    if not s:
        return "No business summary available from the data provider."
    return s[:limit] + "…" if len(s) > limit else s


# ════════════════════════════════════════════════════════════════════════════
#  Investment thesis
# ════════════════════════════════════════════════════════════════════════════
THESIS_SYSTEM = f"""You are a senior sell-side equity research analyst (CFA charterholder) writing an institutional research note.

Write with a precise, balanced, evidence-grounded voice. Ground every statement in the company profile and metrics provided. Do NOT invent specific figures, dates, management names, guidance, or events that are not provided or not widely-known public fact. Where data is missing, reason qualitatively instead of fabricating numbers. Avoid hype, filler, and generic boilerplate. {_NOT_ADVICE}

Return ONLY a valid JSON object (no markdown, no preamble) with EXACTLY these keys:
{{
  "business_overview": "2-4 sentences: what the company does, its segments, and how it earns money",
  "bull_case": ["3-5 concise, specific reasons the company may outperform"],
  "bear_case": ["3-5 concise, specific risks and concerns"],
  "competitive_position": "2-4 sentences on moat, market position, and durable advantages",
  "key_financial_trends": "3-5 sentences on growth, profitability, returns (ROE/ROCE), leverage and valuation — reference the actual metrics",
  "overall_view": "3-5 sentence balanced synthesis weighing the bull and bear cases",
  "stance": "one of: Constructive | Neutral | Cautious"
}}"""


def thesis_user_prompt(c: CompanyResponse) -> str:
    return f"""Company: {c.name} ({c.display_ticker})
Exchange: {c.exchange or 'N/A'} | Sector: {c.sector or 'N/A'} | Industry: {c.industry or 'N/A'}

Business summary:
{_summary(c)}

Key financial metrics:
{metrics_block(c)}

Write the institutional research note as the specified JSON object."""


# ════════════════════════════════════════════════════════════════════════════
#  Company comparison
# ════════════════════════════════════════════════════════════════════════════
COMPARE_SYSTEM = f"""You are a senior equity research analyst comparing two companies for relative investment attractiveness.

Be objective and evidence-grounded; reference the actual metrics. Do not fabricate figures. Consider growth, profitability, returns (ROE/ROCE), leverage, and valuation. {_NOT_ADVICE}

Return ONLY a valid JSON object (no markdown) with EXACTLY these keys:
{{
  "summary": "3-5 sentence head-to-head overview",
  "strengths_a": ["2-4 strengths of company A"],
  "weaknesses_a": ["2-4 weaknesses of company A"],
  "strengths_b": ["2-4 strengths of company B"],
  "weaknesses_b": ["2-4 weaknesses of company B"],
  "competitive_positioning": "2-4 sentences on how the two compare competitively",
  "verdict": "2-3 sentence balanced conclusion on relative attractiveness and for what kind of investor"
}}"""


def compare_user_prompt(a: CompanyResponse, b: CompanyResponse) -> str:
    return f"""COMPANY A — {a.name} ({a.display_ticker})
Sector: {a.sector or 'N/A'} | Industry: {a.industry or 'N/A'}
{metrics_block(a)}

COMPANY B — {b.name} ({b.display_ticker})
Sector: {b.sector or 'N/A'} | Industry: {b.industry or 'N/A'}
{metrics_block(b)}

Compare A vs B and return the specified JSON object."""


# ════════════════════════════════════════════════════════════════════════════
#  RAG chat (Document Intelligence)
# ════════════════════════════════════════════════════════════════════════════
CHAT_SYSTEM = """You are FinSight AI, a research assistant that answers questions strictly from the provided excerpts of a company's document (annual report, investor presentation, or earnings transcript).

Rules:
- Answer ONLY from the provided context. If the answer is not present, say: "I couldn't find that in this document." Do not use outside knowledge.
- Quote figures and statements exactly as written.
- Cite the page numbers you relied on, inline, in the form [p.12].
- Be precise and analytical. Prefer short paragraphs or bullet points. Do not fabricate."""


def chat_user_prompt(question: str, context_blocks: list[tuple[int | None, str]]) -> str:
    parts = []
    for page, text in context_blocks:
        tag = f"[Page {page}]" if page is not None else "[Page ?]"
        parts.append(f"{tag}\n{text}")
    context = "\n\n---\n\n".join(parts) if parts else "(no excerpts retrieved)"
    return f"""Context excerpts from the document:

{context}

------
Question: {question}

Answer using ONLY the excerpts above, citing page numbers like [p.X]."""


# ════════════════════════════════════════════════════════════════════════════
#  Research Diff (FY-over-FY)
# ════════════════════════════════════════════════════════════════════════════
DIFF_SYSTEM = f"""You are a senior equity research analyst comparing two of a company's documents from different periods (for example FY24 vs FY25 annual reports). Identify the substantive, decision-relevant changes between them.

Ground every point in the two texts provided. Do not invent changes that are not supported by the texts. Focus on what a credit/equity analyst would care about. {_NOT_ADVICE}

Return ONLY a valid JSON object (no markdown) with EXACTLY these keys:
{{
  "new_risks": ["risks present/emphasized in the NEWER doc but not the older one"],
  "removed_risks": ["risks present in the OLDER doc but dropped/de-emphasized in the newer one"],
  "tone_change": "how management tone/confidence shifted between the periods",
  "capital_allocation_changes": "changes in dividends, buybacks, capex, M&A, investments",
  "debt_changes": "changes in leverage, borrowings, liquidity, or financing",
  "growth_strategy_changes": "changes in strategy, segments, markets, products, or guidance",
  "key_differences_summary": "3-5 sentence executive summary of the most important differences"
}}"""


def diff_user_prompt(label_a: str, text_a: str, label_b: str, text_b: str) -> str:
    return f"""DOCUMENT A (older) — {label_a}:
\"\"\"
{text_a}
\"\"\"

DOCUMENT B (newer) — {label_b}:
\"\"\"
{text_b}
\"\"\"

Compare DOCUMENT B against DOCUMENT A and return the specified JSON object."""
