"""FAISS per-document vector index, persisted to disk.

Each document gets its own ``{document_id}.faiss`` index under
``DATA_DIR/indices``. Vectors are normalized, so we use ``IndexFlatIP`` (inner
product == cosine similarity). The FAISS row id equals the chunk's ``faiss_id``,
which maps back to the chunk text/page metadata stored in Postgres.

Disk on free-tier hosts is ephemeral; :mod:`app.services.rag` can rebuild a lost
index from the chunk text saved in the database.
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Optional

from ..config import get_settings
from ..logging_config import get_logger

if TYPE_CHECKING:
    import numpy as np

logger = get_logger(__name__)

_index_cache: dict[str, object] = {}


def _indices_dir() -> str:
    path = os.path.join(get_settings().data_dir, "indices")
    os.makedirs(path, exist_ok=True)
    return path


def index_path(document_id: str) -> str:
    return os.path.join(_indices_dir(), f"{document_id}.faiss")


def has_index(document_id: str) -> bool:
    return os.path.exists(index_path(document_id))


def build_index(document_id: str, vectors: "np.ndarray") -> None:
    """Create and persist a FAISS index for the given document's vectors."""
    import faiss  # lazy import

    if vectors.ndim != 2 or vectors.shape[0] == 0:
        raise ValueError("No vectors to index.")
    dim = vectors.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(vectors)
    faiss.write_index(index, index_path(document_id))
    _index_cache[document_id] = index
    logger.info("Built FAISS index for %s (%d vectors, dim=%d)", document_id, vectors.shape[0], dim)


def load_index(document_id: str):
    cached = _index_cache.get(document_id)
    if cached is not None:
        return cached
    if not has_index(document_id):
        return None
    import faiss  # lazy import

    index = faiss.read_index(index_path(document_id))
    _index_cache[document_id] = index
    return index


def search(document_id: str, query_vector: "np.ndarray", top_k: int) -> list[tuple[int, float]]:
    """Return ``[(faiss_id, score), ...]`` for the nearest chunks."""
    index = load_index(document_id)
    if index is None:
        return []
    q = query_vector.reshape(1, -1).astype("float32")
    scores, ids = index.search(q, top_k)
    return [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if i != -1]


def delete_index(document_id: str) -> None:
    _index_cache.pop(document_id, None)
    try:
        path = index_path(document_id)
        if os.path.exists(path):
            os.remove(path)
    except OSError as exc:
        logger.warning("Failed to delete index for %s: %s", document_id, exc)
