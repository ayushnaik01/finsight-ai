"""Document ingestion pipeline.

Runs as a background task after upload: extract text → chunk → embed → build the
FAISS index → persist chunk metadata → flip the document status to ``ready``.
Any failure is captured on the document row so the UI can surface it.
"""

from __future__ import annotations

from ..config import get_settings
from ..logging_config import get_logger
from . import embeddings, pdf, vectorstore
from .supabase_client import get_supabase

logger = get_logger(__name__)

_BATCH = 200


def _update(client, document_id: str, **fields) -> None:
    try:
        client.table("documents").update(fields).eq("id", document_id).execute()
    except Exception as exc:
        logger.error("Failed to update document %s: %s", document_id, exc)


def _save_chunks(client, document_id: str, user_id: str, chunks) -> None:
    rows = [
        {
            "document_id": document_id,
            "user_id": user_id,
            "faiss_id": c.chunk_index,
            "chunk_index": c.chunk_index,
            "page_number": c.page_number,
            "content": c.content,
            "char_count": c.char_count,
        }
        for c in chunks
    ]
    for i in range(0, len(rows), _BATCH):
        client.table("document_chunks").insert(rows[i : i + _BATCH]).execute()


def process_document(document_id: str, user_id: str, content: bytes) -> None:
    client = get_supabase()
    if client is None:
        return
    settings = get_settings()
    try:
        pages = pdf.extract_pages(content)
        num_pages = len(pages)
        chunks = pdf.build_chunks(pages, settings.chunk_size, settings.chunk_overlap)
        if not chunks:
            _update(
                client,
                document_id,
                status="failed",
                num_pages=num_pages,
                error="No extractable text found (the PDF may be scanned/image-only).",
            )
            return

        vectors = embeddings.embed_texts([c.content for c in chunks])
        vectorstore.build_index(document_id, vectors)

        # Idempotent re-processing: clear any prior chunks first.
        try:
            client.table("document_chunks").delete().eq("document_id", document_id).execute()
        except Exception:
            pass
        _save_chunks(client, document_id, user_id, chunks)

        _update(
            client,
            document_id,
            status="ready",
            num_pages=num_pages,
            num_chunks=len(chunks),
            error=None,
        )
        logger.info("Processed document %s: %d pages, %d chunks", document_id, num_pages, len(chunks))
    except Exception as exc:
        logger.exception("Document processing failed for %s", document_id)
        _update(client, document_id, status="failed", error=str(exc)[:500])
