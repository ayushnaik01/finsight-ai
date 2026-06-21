"""Research Diff engine — year-over-year document comparison (Feature 5).

For each document we semantically gather the chunks most relevant to the diff
dimensions (risks, leverage, capital allocation, strategy, tone) using the same
retrieval stack as chat, then ask the LLM for a structured comparison. This keeps
the context focused and relevant rather than just feeding the first few pages.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from ..config import get_settings
from ..deps import CurrentUser, get_current_user, limiter
from ..logging_config import get_logger
from ..models.schemas import DiffRequest, DiffResponse, MessageResponse, ResearchDiff, SavedDiffItem
from ..services import llm, prompts, rag
from ..services.llm import LLMError, LLMNotConfigured
from ..services.supabase_client import get_supabase
from ..utils.coerce import as_str, as_str_list

logger = get_logger(__name__)
router = APIRouter(prefix="/diff", tags=["diff"])
settings = get_settings()

_DIFF_QUERIES = [
    "key risk factors and risks to the business",
    "debt, borrowings, leverage, liquidity and financing",
    "capital allocation, dividends, share buybacks, capital expenditure and acquisitions",
    "growth strategy, outlook, guidance and future plans",
    "management discussion and performance commentary",
]
_BUDGET_CHARS = 9000


def _require_supabase():
    client = get_supabase()
    if client is None:
        raise HTTPException(status_code=503, detail="Research Diff requires Supabase to be configured.")
    return client


def _gather_context(document_id: str, user_id: str, budget: int) -> str:
    """Collect the most diff-relevant chunks for a document, in document order."""
    selected: dict[int, str] = {}
    for query in _DIFF_QUERIES:
        for r in rag.retrieve(document_id, user_id, query, 3):
            selected.setdefault(r["chunk_index"], r["content"])

    if not selected:  # retrieval unavailable -> fall back to leading chunks
        client = get_supabase()
        rows = (
            client.table("document_chunks")
            .select("chunk_index,content")
            .eq("document_id", document_id)
            .eq("user_id", user_id)
            .order("chunk_index")
            .limit(40)
            .execute()
            .data
            or []
        )
        for r in rows:
            selected.setdefault(r["chunk_index"], r["content"])

    out, total = [], 0
    for _, content in sorted(selected.items()):
        if total + len(content) > budget:
            break
        out.append(content)
        total += len(content)
    return "\n\n".join(out)


def _build_diff(d: dict) -> ResearchDiff:
    return ResearchDiff(
        new_risks=as_str_list(d.get("new_risks")),
        removed_risks=as_str_list(d.get("removed_risks")),
        tone_change=as_str(d.get("tone_change")),
        capital_allocation_changes=as_str(d.get("capital_allocation_changes")),
        debt_changes=as_str(d.get("debt_changes")),
        growth_strategy_changes=as_str(d.get("growth_strategy_changes")),
        key_differences_summary=as_str(d.get("key_differences_summary")),
    )


def _persist(user: CurrentUser, body: DiffRequest, label_a, label_b, diff: ResearchDiff) -> Optional[str]:
    client = get_supabase()
    if client is None:
        return None
    try:
        res = (
            client.table("diff_reports")
            .insert(
                {
                    "user_id": user.id,
                    "document_a_id": body.document_a_id,
                    "document_b_id": body.document_b_id,
                    "label_a": label_a,
                    "label_b": label_b,
                    "payload": diff.model_dump(),
                    "model": llm.model_name(),
                }
            )
            .execute()
        )
        return res.data[0]["id"] if res.data else None
    except Exception as exc:
        logger.warning("Failed to save diff report: %s", exc)
        return None


@router.post("", response_model=DiffResponse)
@limiter.limit(settings.rate_limit_ai)
async def research_diff(
    request: Request,
    body: DiffRequest,
    user: CurrentUser = Depends(get_current_user),
) -> DiffResponse:
    if body.document_a_id == body.document_b_id:
        raise HTTPException(status_code=400, detail="Please choose two different documents.")

    client = _require_supabase()
    docs = (
        client.table("documents")
        .select("id,status,fiscal_year,file_name")
        .in_("id", [body.document_a_id, body.document_b_id])
        .eq("user_id", user.id)
        .execute()
        .data
        or []
    )
    by_id = {d["id"]: d for d in docs}
    da, db = by_id.get(body.document_a_id), by_id.get(body.document_b_id)
    if not da or not db:
        raise HTTPException(status_code=404, detail="One or both documents were not found.")
    for d in (da, db):
        if d.get("status") != "ready":
            raise HTTPException(
                status_code=409,
                detail=f"Document '{d.get('file_name')}' is not ready (status: {d.get('status')}).",
            )

    label_a = body.label_a or da.get("fiscal_year") or da.get("file_name") or "Document A"
    label_b = body.label_b or db.get("fiscal_year") or db.get("file_name") or "Document B"

    text_a = _gather_context(body.document_a_id, user.id, _BUDGET_CHARS)
    text_b = _gather_context(body.document_b_id, user.id, _BUDGET_CHARS)
    if not text_a or not text_b:
        raise HTTPException(
            status_code=409, detail="Could not extract comparable text from one or both documents."
        )

    try:
        raw = llm.chat_json(
            prompts.DIFF_SYSTEM,
            prompts.diff_user_prompt(label_a, text_a, label_b, text_b),
            max_tokens=2600,
        )
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMError as exc:
        logger.error("Diff generation failed: %s", exc)
        raise HTTPException(status_code=502, detail="AI diff generation failed. Please retry.")

    diff = _build_diff(raw)
    report_id = _persist(user, body, label_a, label_b, diff) if body.save else None

    return DiffResponse(
        label_a=label_a,
        label_b=label_b,
        diff=diff,
        model=llm.model_name(),
        report_id=report_id,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


# ── Saved diffs / history (bonus) ────────────────────────────────────────────
@router.get("", response_model=list[SavedDiffItem])
async def list_diffs(user: CurrentUser = Depends(get_current_user)) -> list[SavedDiffItem]:
    client = _require_supabase()
    res = (
        client.table("diff_reports")
        .select("id,label_a,label_b,created_at")
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )
    return [SavedDiffItem(**r) for r in (res.data or [])]


@router.get("/{report_id}", response_model=DiffResponse)
async def get_diff(report_id: str, user: CurrentUser = Depends(get_current_user)) -> DiffResponse:
    client = _require_supabase()
    res = (
        client.table("diff_reports")
        .select("*")
        .eq("id", report_id)
        .eq("user_id", user.id)
        .limit(1)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail="Diff report not found.")
    row = res.data[0]
    return DiffResponse(
        label_a=row.get("label_a") or "Document A",
        label_b=row.get("label_b") or "Document B",
        diff=ResearchDiff(**(row.get("payload") or {})),
        model=row.get("model") or "",
        report_id=row.get("id"),
        generated_at=row.get("created_at") or "",
    )


@router.delete("/{report_id}", response_model=MessageResponse)
async def delete_diff(report_id: str, user: CurrentUser = Depends(get_current_user)) -> MessageResponse:
    client = _require_supabase()
    client.table("diff_reports").delete().eq("id", report_id).eq("user_id", user.id).execute()
    return MessageResponse(message="Diff report deleted.")
