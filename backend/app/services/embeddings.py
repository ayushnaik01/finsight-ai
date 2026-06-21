"""Local sentence-transformer embeddings (free, no external API).

The model is loaded once on first use. Embeddings are L2-normalized so cosine
similarity reduces to an inner product (used by the FAISS IndexFlatIP).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..config import get_settings
from ..logging_config import get_logger

if TYPE_CHECKING:  # avoid importing numpy at module load
    import numpy as np

logger = get_logger(__name__)

_model = None


def _get_model():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # lazy import

        name = get_settings().embedding_model
        logger.info("Loading embedding model: %s", name)
        _model = SentenceTransformer(name)
    return _model


def embedding_dim() -> int:
    return int(_get_model().get_sentence_embedding_dimension())


def embed_texts(texts: list[str]) -> "np.ndarray":
    model = _get_model()
    vectors = model.encode(
        texts,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
        batch_size=32,
    )
    return vectors.astype("float32")


def embed_query(text: str) -> "np.ndarray":
    return embed_texts([text])[0]
