#!/usr/bin/env python3
"""Walk `data/ingested/<source>/**/*.md` and (re-)embed every file into Chroma.

Use after dumping institutional docs into `data/ingested/institutional_docs/` or if the
Chroma store ever gets out of sync with the markdown ledger.

Idempotent: unchanged files are skipped by content-hash.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.config import get_settings  # noqa: E402
from app.logging import get_logger, setup_logging  # noqa: E402
from app.rag.store import get_store  # noqa: E402


SUPPORTED_SUFFIXES = {".md", ".markdown", ".txt"}


def main() -> int:
    settings = get_settings()
    setup_logging(settings.app_log_level)
    log = get_logger("reindex_rag")

    root = settings.ingest_dir_path
    if not root.exists():
        log.warning("no ingest root at %s; nothing to do", root)
        return 0

    store = get_store()
    counts: Counter[str] = Counter()
    skipped: Counter[str] = Counter()

    for source_dir in sorted(p for p in root.iterdir() if p.is_dir()):
        source = source_dir.name
        for path in source_dir.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in SUPPORTED_SUFFIXES:
                continue
            rel = path.relative_to(root)
            try:
                doc_id = store.add_file(
                    path,
                    source=source,
                    source_ref=str(rel),
                    extra_metadata={"source_path": str(rel)},
                )
            except Exception as e:
                log.warning("failed to index %s: %s", path, e)
                skipped[source] += 1
                continue
            if doc_id is None:
                skipped[source] += 1
            else:
                counts[source] += 1

    for source in sorted(set(counts) | set(skipped)):
        log.info("%-22s indexed=%d skipped/unchanged=%d", source, counts[source], skipped[source])
    log.info("done. total indexed=%d", sum(counts.values()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
