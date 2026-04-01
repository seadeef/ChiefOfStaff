"""Watches `data/ingested/institutional_docs/` and indexes anything new/changed into RAG.

No task creation or triage — these are background reference documents, not actionable messages.
We only write a `rag_document` row via the RAG store (which also de-dupes by content hash).

Runs every 60s as part of the worker. `watcher` integration is lightweight: we just glob the tree
and let RAG skip unchanged files.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from ..config import get_settings
from ..logging import get_logger
from ..rag.store import get_store
from .base import Ingestor

log = get_logger(__name__)

_ACCEPT_EXT = {".md", ".txt", ".pdf"}


class InstitutionalDocsIngestor(Ingestor):
    source = "institutional_docs"

    def poll(self) -> list[dict[str, Any]]:
        settings = get_settings()
        root = settings.institutional_docs_dir_path
        root.mkdir(parents=True, exist_ok=True)
        out: list[dict[str, Any]] = []
        store = get_store()
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in _ACCEPT_EXT:
                continue
            path_to_index = path
            if path.suffix.lower() == ".pdf":
                md_path = self._pdf_to_markdown(path)
                if md_path is None:
                    continue
                path_to_index = md_path
            try:
                rag_id = store.add_file(
                    path_to_index,
                    source=self.source,
                    source_ref=str(path.relative_to(root)),
                    extra_metadata={"origin_path": str(path)},
                )
                if rag_id:
                    out.append({"path": str(path), "rag_doc_id": rag_id})
            except Exception as e:
                log.warning("institutional_docs index %s failed: %s", path, e)
        return out

    def _pdf_to_markdown(self, path: Path) -> Path | None:
        """Convert a PDF to a sibling .md so RAG re-indexes only when the PDF changes."""
        try:
            from pdfminer.high_level import extract_text
        except ImportError:
            log.info("pdfminer.six not installed; skipping pdf %s", path)
            return None
        md_path = path.with_suffix(path.suffix + ".md")
        try:
            if md_path.exists() and md_path.stat().st_mtime >= path.stat().st_mtime:
                return md_path
            with open(path, "rb") as fh:
                text = extract_text(io.BytesIO(fh.read())) or ""
            md_path.write_text(f"# {path.stem}\n\n{text}\n", encoding="utf-8")
            return md_path
        except Exception as e:
            log.warning("pdf extract %s failed: %s", path, e)
            return None
