"""AI Research Chat over documents — RAG with citations (Feature 4)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from ..config import get_settings
from ..deps import CurrentUser, get_current_user, limiter
from ..logging_config import get_logger
from ..models.schemas import (
    ChatMessageItem,
    ChatRequest,
    ChatResponse,
    ChatSessionDetail,
    ChatSessionListResponse,
    ChatSessionSummary,
    Citation,
)
from ..services import llm, rag
from ..services.llm import LLMError, LLMNotConfigured
from ..services.supabase_client import get_supabase

logger = get_logger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])
settings = get_settings()


def _require_supabase():
    client = get_supabase()
    if client is None:
        raise HTTPException(status_code=503, detail="Chat requires Supabase to be configured.")
    return client


def _snippet(text: str, limit: int = 240) -> str:
    text = " ".join((text or "").split())
    return text[:limit] + "…" if len(text) > limit else text


def _save_message(client, session_id, user_id, role, content, citations) -> Optional[dict]:
    try:
        res = (
            client.table("chat_messages")
            .insert(
                {
                    "session_id": session_id,
                    "user_id": user_id,
                    "role": role,
                    "content": content,
                    "citations": citations,
                }
            )
            .execute()
        )
        return res.data[0] if res.data else None
    except Exception as exc:
        logger.warning("Failed to save chat message: %s", exc)
        return None


@router.post("", response_model=ChatResponse)
@limiter.limit(settings.rate_limit_ai)
async def chat(
    request: Request,
    body: ChatRequest,
    user: CurrentUser = Depends(get_current_user),
) -> ChatResponse:
    if not body.message or not body.message.strip():
        raise HTTPException(status_code=400, detail="Message is required.")
    if not body.document_id:
        raise HTTPException(status_code=400, detail="document_id is required to chat about a document.")

    client = _require_supabase()

    doc = (
        client.table("documents")
        .select("id,status,ticker,file_name")
        .eq("id", body.document_id)
        .eq("user_id", user.id)
        .limit(1)
        .execute()
    )
    if not doc.data:
        raise HTTPException(status_code=404, detail="Document not found.")
    d = doc.data[0]
    if d.get("status") != "ready":
        raise HTTPException(status_code=409, detail=f"Document is not ready yet (status: {d.get('status')}).")

    try:
        text, results = rag.answer(body.document_id, user.id, body.message, body.top_k)
    except LLMNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LLMError as exc:
        logger.error("Chat generation failed: %s", exc)
        raise HTTPException(status_code=502, detail="AI chat failed. Please retry.")

    citations = [
        Citation(
            page_number=r["page_number"],
            chunk_index=r["chunk_index"],
            snippet=_snippet(r["content"]),
            score=round(r["score"], 4),
        )
        for r in results
    ]

    # Create the session lazily on the first message.
    session_id = body.session_id
    if not session_id:
        try:
            title = _snippet(body.message, 60)
            res = (
                client.table("chat_sessions")
                .insert(
                    {
                        "user_id": user.id,
                        "document_id": body.document_id,
                        "ticker": d.get("ticker"),
                        "title": title or "New chat",
                    }
                )
                .execute()
            )
            session_id = res.data[0]["id"] if res.data else None
        except Exception as exc:
            logger.warning("Failed to create chat session: %s", exc)

    if session_id:
        _save_message(client, session_id, user.id, "user", body.message, [])
        _save_message(client, session_id, user.id, "assistant", text, [c.model_dump() for c in citations])
        try:
            client.table("chat_sessions").update({"title": _snippet(body.message, 60)}).eq(
                "id", session_id
            ).eq("user_id", user.id).execute()
        except Exception:
            pass

    return ChatResponse(answer=text, citations=citations, session_id=session_id, model=llm.model_name())


@router.get("/sessions", response_model=ChatSessionListResponse)
async def list_sessions(user: CurrentUser = Depends(get_current_user)) -> ChatSessionListResponse:
    client = _require_supabase()
    res = (
        client.table("chat_sessions")
        .select("id,title,document_id,ticker,updated_at")
        .eq("user_id", user.id)
        .order("updated_at", desc=True)
        .execute()
    )
    return ChatSessionListResponse(
        sessions=[ChatSessionSummary(**r) for r in (res.data or [])]
    )


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
async def get_session(
    session_id: str, user: CurrentUser = Depends(get_current_user)
) -> ChatSessionDetail:
    client = _require_supabase()
    sess = (
        client.table("chat_sessions")
        .select("id,title,document_id,ticker,updated_at")
        .eq("id", session_id)
        .eq("user_id", user.id)
        .limit(1)
        .execute()
    )
    if not sess.data:
        raise HTTPException(status_code=404, detail="Session not found.")

    msgs = (
        client.table("chat_messages")
        .select("id,role,content,citations,created_at")
        .eq("session_id", session_id)
        .eq("user_id", user.id)
        .order("created_at", desc=False)
        .execute()
    )
    messages = [
        ChatMessageItem(
            id=m["id"],
            role=m["role"],
            content=m["content"],
            citations=[Citation(**c) for c in (m.get("citations") or [])],
            created_at=m.get("created_at"),
        )
        for m in (msgs.data or [])
    ]
    return ChatSessionDetail(session=ChatSessionSummary(**sess.data[0]), messages=messages)
