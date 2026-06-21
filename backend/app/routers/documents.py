"""Document upload & management (Feature 3)."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
)

from ..config import get_settings
from ..deps import CurrentUser, get_current_user
from ..logging_config import get_logger
from ..models.schemas import DocumentListResponse, DocumentResponse, MessageResponse
from ..services import ingest, vectorstore
from ..services.supabase_client import get_supabase, remove_pdf, upload_pdf

logger = get_logger(__name__)
router = APIRouter(prefix="/documents", tags=["documents"])
settings = get_settings()

ALLOWED_DOC_TYPES = {"annual_report", "investor_presentation", "earnings_transcript", "other"}


def _require_supabase():
    client = get_supabase()
    if client is None:
        raise HTTPException(
            status_code=503,
            detail="Document features require Supabase to be configured on the server.",
        )
    return client


def _row_to_response(row: dict) -> DocumentResponse:
    return DocumentResponse(
        id=row["id"],
        ticker=row.get("ticker"),
        doc_type=row.get("doc_type", "other"),
        fiscal_year=row.get("fiscal_year"),
        file_name=row["file_name"],
        status=row.get("status", "pending"),
        num_pages=row.get("num_pages") or 0,
        num_chunks=row.get("num_chunks") or 0,
        error=row.get("error"),
        created_at=row.get("created_at"),
    )


@router.post("", response_model=DocumentResponse)
async def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    doc_type: str = Form("annual_report"),
    ticker: Optional[str] = Form(None),
    fiscal_year: Optional[str] = Form(None),
    user: CurrentUser = Depends(get_current_user),
) -> DocumentResponse:
    """Upload a PDF; text extraction + embedding runs in the background."""
    client = _require_supabase()

    filename = file.filename or "document.pdf"
    is_pdf = file.content_type in ("application/pdf", "application/x-pdf") or filename.lower().endswith(".pdf")
    if not is_pdf:
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail=f"File exceeds the {settings.max_upload_mb} MB limit.")
    if not content[:5].startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="File does not appear to be a valid PDF.")

    if doc_type not in ALLOWED_DOC_TYPES:
        doc_type = "other"

    document_id = str(uuid.uuid4())
    storage_path = f"{user.id}/{document_id}.pdf"
    upload_pdf(storage_path, content)  # best-effort; processing uses the in-memory bytes

    row = {
        "id": document_id,
        "user_id": user.id,
        "ticker": (ticker or None),
        "doc_type": doc_type,
        "fiscal_year": (fiscal_year or None),
        "file_name": filename,
        "storage_path": storage_path,
        "status": "processing",
    }
    try:
        res = client.table("documents").insert(row).execute()
        saved = res.data[0] if res.data else row
    except Exception:
        logger.exception("Failed to create document record")
        raise HTTPException(status_code=500, detail="Failed to create document record.")

    background.add_task(ingest.process_document, document_id, user.id, content)
    return _row_to_response(saved)


@router.get("", response_model=DocumentListResponse)
async def list_documents(user: CurrentUser = Depends(get_current_user)) -> DocumentListResponse:
    client = _require_supabase()
    res = (
        client.table("documents")
        .select("*")
        .eq("user_id", user.id)
        .order("created_at", desc=True)
        .execute()
    )
    return DocumentListResponse(documents=[_row_to_response(r) for r in (res.data or [])])


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: str, user: CurrentUser = Depends(get_current_user)
) -> DocumentResponse:
    client = _require_supabase()
    res = (
        client.table("documents")
        .select("*")
        .eq("id", document_id)
        .eq("user_id", user.id)
        .limit(1)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail="Document not found.")
    return _row_to_response(res.data[0])


@router.delete("/{document_id}", response_model=MessageResponse)
async def delete_document(
    document_id: str, user: CurrentUser = Depends(get_current_user)
) -> MessageResponse:
    client = _require_supabase()
    res = (
        client.table("documents")
        .select("storage_path")
        .eq("id", document_id)
        .eq("user_id", user.id)
        .limit(1)
        .execute()
    )
    if not res.data:
        raise HTTPException(status_code=404, detail="Document not found.")

    storage_path = res.data[0].get("storage_path")
    client.table("documents").delete().eq("id", document_id).eq("user_id", user.id).execute()
    if storage_path:
        remove_pdf(storage_path)
    vectorstore.delete_index(document_id)
    return MessageResponse(message="Document deleted.")
