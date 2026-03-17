"""ChromaDB wrapper.

One persistent client rooted at `settings.rag_dir_path`. One collection (name from settings). Every
chunk's id is `{rag_doc_id}:{chunk_index}` so re-indexing a file first deletes its old chunks
atomically.

We keep `rag_document` rows in SQL as the deterministic ledger of what has been indexed — Chroma
stores the vectors; SQL stores content-hash + chunk_count + metadata so we can detect unchanged
files without re-embedding.
"""

from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from sqlalchemy import select

from ..config import get_settings
from ..db.engine import session_scope
from ..db.models import RagDocument
from ..logging import get_logger
from ..utils.ids import new_id
from ..utils.timeparse import now_utc
from .chunker import Chunk, chunk_markdown
from .embedder import embed

log = get_logger(__name__)


@dataclass
class QueryHit:
    id: str
    text: str
    metadata: dict[str, Any]
    score: float  # cosine similarity (0..1), higher is better


class RagStore:
    def __init__(self):
        self._client = None
        self._collection = None
        self._lock = threading.Lock()

    # ─── chroma plumbing ───────────────────────────────────────────────
    def _client_lazy(self):
        if self._client is not None:
            return self._client
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("chromadb not installed") from e
        settings = get_settings()
        settings.rag_dir_path.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=str(settings.rag_dir_path),
            settings=ChromaSettings(anonymized_telemetry=False, allow_reset=False),
        )
        return self._client

    def _collection_lazy(self):
        if self._collection is not None:
            return self._collection
        with self._lock:
            if self._collection is not None:
                return self._collection
            client = self._client_lazy()
            name = get_settings().rag_collection
            self._collection = client.get_or_create_collection(
                name=name,
                metadata={"hnsw:space": "cosine"},
            )
            return self._collection

    # ─── public API ────────────────────────────────────────────────────
    def add_file(
        self,
        path: str | Path,
        *,
        source: str,
        source_ref: str | None = None,
        extra_metadata: dict[str, Any] | None = None,
    ) -> str | None:
        """Index a markdown file. Returns the rag_document id, or None if unchanged."""
        path = Path(path)
        if not path.exists():
            log.warning("rag add_file skipped; path missing: %s", path)
            return None
        text = path.read_text(encoding="utf-8", errors="replace")
        content_hash = hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()

        with session_scope() as db:
            existing = db.execute(
                select(RagDocument).where(RagDocument.path == str(path))
            ).scalars().first()
            if existing and existing.content_hash == content_hash:
                return None  # unchanged
            doc_id = existing.id if existing else new_id("rag")

        chunks = chunk_markdown(text, source=source, source_ref=source_ref, extra_metadata=extra_metadata)
        if not chunks:
            log.debug("rag add_file %s produced 0 chunks; skipping", path)
            return None

        self._replace(doc_id, chunks)

        with session_scope() as db:
            row = db.execute(select(RagDocument).where(RagDocument.id == doc_id)).scalars().first()
            if row is None:
                row = RagDocument(
                    id=doc_id,
                    source=source,
                    source_ref=source_ref,
                    path=str(path),
                    content_hash=content_hash,
                    chunk_count=len(chunks),
                    indexed_at=now_utc(),
                    metadata_json=extra_metadata or {},
                )
                db.add(row)
            else:
                row.source = source
                row.source_ref = source_ref
                row.path = str(path)
                row.content_hash = content_hash
                row.chunk_count = len(chunks)
                row.indexed_at = now_utc()
                if extra_metadata:
                    row.metadata_json = extra_metadata
        return doc_id

    def add_text(
        self,
        *,
        text: str,
        source: str,
        source_ref: str | None = None,
        extra_metadata: dict[str, Any] | None = None,
    ) -> str:
        """Index an in-memory blob (e.g., a memory note). Returns the rag_document id."""
        content_hash = hashlib.sha256(text.encode("utf-8", errors="replace")).hexdigest()
        doc_id = new_id("rag")
        chunks = chunk_markdown(text, source=source, source_ref=source_ref, extra_metadata=extra_metadata)
        if not chunks:
            return doc_id
        self._replace(doc_id, chunks)

        with session_scope() as db:
            db.add(
                RagDocument(
                    id=doc_id,
                    source=source,
                    source_ref=source_ref,
                    path=None,
                    content_hash=content_hash,
                    chunk_count=len(chunks),
                    indexed_at=now_utc(),
                    metadata_json=extra_metadata or {},
                )
            )
        return doc_id

    def delete(self, rag_doc_id: str) -> None:
        col = self._collection_lazy()
        ids = [f"{rag_doc_id}:{i}" for i in range(512)]  # best-effort; chroma ignores missing
        try:
            col.delete(where={"rag_doc_id": rag_doc_id})
        except Exception:
            col.delete(ids=ids)
        with session_scope() as db:
            row = db.execute(select(RagDocument).where(RagDocument.id == rag_doc_id)).scalars().first()
            if row:
                db.delete(row)

    def query(
        self,
        q: str,
        *,
        k: int = 6,
        sources: Iterable[str] | None = None,
        extra_where: dict[str, Any] | None = None,
    ) -> list[QueryHit]:
        col = self._collection_lazy()
        where: dict[str, Any] = {}
        if sources:
            where["source"] = {"$in": list(sources)}
        if extra_where:
            where.update(extra_where)
        vec = embed([q])[0]
        res = col.query(
            query_embeddings=[vec],
            n_results=k,
            where=where or None,
            include=["documents", "metadatas", "distances"],
        )
        hits: list[QueryHit] = []
        docs = res.get("documents", [[]])[0]
        metas = res.get("metadatas", [[]])[0]
        dists = res.get("distances", [[]])[0]
        ids = res.get("ids", [[]])[0]
        for i, doc in enumerate(docs):
            dist = float(dists[i]) if i < len(dists) else 1.0
            hits.append(
                QueryHit(
                    id=ids[i] if i < len(ids) else f"hit_{i}",
                    text=doc,
                    metadata=dict(metas[i]) if i < len(metas) and metas[i] else {},
                    score=max(0.0, 1.0 - dist),
                )
            )
        return hits

    def count(self) -> int:
        try:
            return int(self._collection_lazy().count())
        except Exception:
            return 0

    # ─── internal ──────────────────────────────────────────────────────
    def _replace(self, rag_doc_id: str, chunks: list[Chunk]) -> None:
        col = self._collection_lazy()
        try:
            col.delete(where={"rag_doc_id": rag_doc_id})
        except Exception as e:
            log.debug("rag delete-before-replace failed (ok if new): %s", e)
        ids = [f"{rag_doc_id}:{i}" for i in range(len(chunks))]
        texts = [c.text for c in chunks]
        metas = []
        for i, c in enumerate(chunks):
            m = dict(c.metadata)
            m["rag_doc_id"] = rag_doc_id
            m["chunk_index"] = i
            metas.append(m)
        vecs = embed(texts)
        col.add(ids=ids, documents=texts, metadatas=metas, embeddings=vecs)


_store: RagStore | None = None


def get_store() -> RagStore:
    global _store
    if _store is None:
        _store = RagStore()
    return _store
