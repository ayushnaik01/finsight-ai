"""Retrieval-Augmented Generation over a single document.

Embeds the query, searches the document's FAISS index, maps hits back to chunk
text/pages from Postgres, and asks the LLM to answer using only those excerpts
(with page citations). If the on-disk index is missing (ephemeral free-tier
disk), it is transparently rebuilt from the chunk text stored in the database.
"""

from __future__ import annotations

from typing import Optional

from ..config import get_settings
from ..logging_config import get_logger
from . import embeddings, llm, prompts, vectorstore
from .supabase_client import get_supabase

logger = get_logger(__name__)


def _fetch_chunks(client, document_id: str, user_id: str, faiss_ids: Optional[list[int]] = None):
    q = (
        client.table("document_chunks")
        .select("faiss_id,page_number,content,chunk_index")
        .eq("document_id", document_id)
        .eq("user_id", user_id)
    )
    if faiss_ids is not None:
        q = q.in_("faiss_id", faiss_ids)
    return q.execute().data or []


def ensure_index(document_id: str, user_id: str) -> int:
    """Make sure a searchable index exists. Returns a positive count if usable."""
    client = get_supabase()
    if client is None:
        return 0
    if vectorstore.has_index(document_id):
        return 1
    rows = _fetch_chunks(client, document_id, user_id)
    if not rows:
        return 0
    rows.sort(key=lambda r: r["faiss_id"])  # align FAISS positions with faiss_id
    vectors = embeddings.embed_texts([r["content"] for r in rows])
    vectorstore.build_index(document_id, vectors)
    logger.info("Rebuilt FAISS index for %s from %d DB chunks", document_id, len(rows))
    return len(rows)


def retrieve(document_id: str, user_id: str, query: str, top_k: int) -> list[dict]:
    client = get_supabase()
    if client is None or not ensure_index(document_id, user_id):
        return []

    hits = vectorstore.search(document_id, embeddings.embed_query(query), top_k)
    if not hits:
        return []

    rows = _fetch_chunks(client, document_id, user_id, faiss_ids=[fid for fid, _ in hits])
    by_id = {r["faiss_id"]: r for r in rows}

    results: list[dict] = []
    for fid, score in hits:
        r = by_id.get(fid)
        if r:
            results.append(
                {
                    "page_number": r.get("page_number"),
                    "content": r["content"],
                    "chunk_index": r.get("chunk_index", fid),
                    "score": score,
                }
            )
    return results


def answer(document_id: str, user_id: str, question: str, top_k: Optional[int] = None) -> tuple[str, list[dict]]:
    k = top_k or get_settings().rag_top_k
    results = retrieve(document_id, user_id, question, k)
    if not results:
        return (
            "I couldn't find relevant content for that in this document. It may still be "
            "processing, or it has no extractable text.",
            [],
        )
    context = [(r["page_number"], r["content"]) for r in results]
    text = llm.chat_text(prompts.CHAT_SYSTEM, prompts.chat_user_prompt(question, context), temperature=0.2)
    return text, results
