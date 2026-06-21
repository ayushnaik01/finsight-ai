"""PDF text extraction (PyMuPDF) and page-aware chunking.

Chunks are tagged with their source page so that RAG answers can cite exact
pages. We chunk within page boundaries (a chunk never spans two pages), which
keeps citations precise at the cost of slightly smaller chunks near page ends.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Chunk:
    chunk_index: int       # global sequential index within the document
    page_number: int       # 1-indexed source page
    content: str
    char_count: int


def _normalize_ws(text: str) -> str:
    text = text.replace(" ", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages(content: bytes) -> list[tuple[int, str]]:
    """Return ``[(page_number, text), ...]`` (1-indexed) for a PDF byte stream."""
    import fitz  # PyMuPDF, lazy import

    pages: list[tuple[int, str]] = []
    with fitz.open(stream=content, filetype="pdf") as doc:
        for i, page in enumerate(doc):
            pages.append((i + 1, _normalize_ws(page.get_text("text") or "")))
    return pages


def _chunk_text(text: str, size: int, overlap: int) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]

    chunks: list[str] = []
    start, n = 0, len(text)
    while start < n:
        end = min(start + size, n)
        # Prefer to break on whitespace in the last 40% of the window.
        if end < n:
            brk = text.rfind(" ", start + int(size * 0.6), end)
            if brk != -1:
                end = brk
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= n:
            break
        start = max(end - overlap, start + 1)
    return chunks


def build_chunks(pages: list[tuple[int, str]], size: int, overlap: int) -> list[Chunk]:
    """Flatten pages into page-tagged, overlapping chunks."""
    out: list[Chunk] = []
    idx = 0
    for page_no, text in pages:
        for piece in _chunk_text(text, size, overlap):
            out.append(Chunk(chunk_index=idx, page_number=page_no, content=piece, char_count=len(piece)))
            idx += 1
    return out
