"""Lazy, singleton wrapper around sentence-transformers.

Loading the model is slow and memory-heavy (~100MB), so we do it exactly once per process. The
embedder lives outside of ChromaDB so we can reuse the same instance for ad-hoc similarity
comparisons (e.g., reranking memory notes).
"""

from __future__ import annotations

import threading
from typing import Sequence

from ..config import get_settings
from ..logging import get_logger

log = get_logger(__name__)

_MODEL = None
_LOCK = threading.Lock()


def get_model():
    global _MODEL
    if _MODEL is not None:
        return _MODEL
    with _LOCK:
        if _MODEL is not None:
            return _MODEL
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as e:  # pragma: no cover
            raise RuntimeError(
                "sentence-transformers is required for local RAG; pip install -r requirements.txt"
            ) from e
        name = get_settings().rag_embed_model
        log.info("loading embedding model %s (first call; may be slow)...", name)
        _MODEL = SentenceTransformer(name)
        log.info("embedding model ready")
        return _MODEL


def embed(texts: Sequence[str]) -> list[list[float]]:
    model = get_model()
    vecs = model.encode(list(texts), convert_to_numpy=True, show_progress_bar=False, normalize_embeddings=True)
    return [v.tolist() for v in vecs]


def embed_one(text: str) -> list[float]:
    return embed([text])[0]
