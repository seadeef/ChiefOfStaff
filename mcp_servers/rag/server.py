"""Local-RAG MCP server.

Tools:
- `rag_query(q, k=6, sources=None)` → list of `{text, score, metadata}` hits.
- `rag_ingest_file(path, source, source_ref)` → `{rag_doc_id}`.
- `rag_ingest_dir(path, source, recursive=True)` → `{count}`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.logging import get_logger
from app.rag.store import get_store

log = get_logger("mcp.rag")


def _query(q: str, k: int = 6, sources: list[str] | None = None) -> list[dict[str, Any]]:
    hits = get_store().query(q, k=k, sources=sources)
    return [
        {"text": h.text, "score": h.score, "metadata": h.metadata}
        for h in hits
    ]


def _ingest_file(path: str, source: str, source_ref: str | None = None) -> dict[str, Any]:
    rag_id = get_store().add_file(path, source=source, source_ref=source_ref)
    return {"rag_doc_id": rag_id, "path": path}


def _ingest_dir(path: str, source: str, recursive: bool = True) -> dict[str, Any]:
    root = Path(path)
    if not root.exists():
        return {"count": 0, "error": f"missing path {path}"}
    pattern = "**/*.md" if recursive else "*.md"
    count = 0
    store = get_store()
    for p in root.glob(pattern):
        if store.add_file(p, source=source, source_ref=str(p.relative_to(root))):
            count += 1
    return {"count": count}


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("rag")

    @mcp.tool()
    def rag_query(q: str, k: int = 6, sources: list[str] | None = None) -> list[dict[str, Any]]:
        """Semantic search over ingested markdown (email/slack/gdrive/imessage/memory/institutional_docs)."""
        return _query(q, k=k, sources=sources)

    @mcp.tool()
    def rag_ingest_file(path: str, source: str, source_ref: str | None = None) -> dict[str, Any]:
        """Index a single markdown file into the local RAG collection."""
        return _ingest_file(path, source, source_ref)

    @mcp.tool()
    def rag_ingest_dir(path: str, source: str, recursive: bool = True) -> dict[str, Any]:
        """Index every `.md` file under `path` into the local RAG collection."""
        return _ingest_dir(path, source, recursive=recursive)

    mcp.run()


if __name__ == "__main__":  # pragma: no cover
    main()
