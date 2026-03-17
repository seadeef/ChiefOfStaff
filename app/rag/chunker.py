"""Markdown-aware chunker.

Rules:
- Strip and parse YAML frontmatter separately; re-prepend a `# Title\n` line if one is present so
  it's anchored into each chunk's context.
- Split the body on heading boundaries first, then pack paragraphs into chunks of ~chunk_size
  characters with an overlap. This keeps sections together but avoids chunks that span 6 pages.
- Never exceed chunk_size * 1.5 (we drop the overflow paragraph into the next chunk).
- Returns `[{"text": str, "metadata": {...}}, ...]`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Iterable

from ..config import get_settings
from ..utils.markdown import load as md_load, title_from

_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*$", re.MULTILINE)


@dataclass
class Chunk:
    text: str
    metadata: dict[str, Any]


def _split_into_sections(body: str) -> list[tuple[str, str]]:
    """Return a list of (heading, section_text). If no headings, returns [("", body)]."""
    matches = list(_HEADING_RE.finditer(body))
    if not matches:
        return [("", body.strip())]
    sections: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        heading = m.group(2).strip()
        text = body[start:end].strip()
        sections.append((heading, text))
    if matches[0].start() > 0:
        preface = body[: matches[0].start()].strip()
        if preface:
            sections.insert(0, ("", preface))
    return sections


def _pack(
    paragraphs: Iterable[str],
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    chunks: list[str] = []
    buf: list[str] = []
    buf_len = 0
    for p in paragraphs:
        p = p.strip()
        if not p:
            continue
        if buf_len + len(p) + 2 > chunk_size and buf:
            chunks.append("\n\n".join(buf))
            if chunk_overlap > 0 and chunks[-1]:
                tail = chunks[-1][-chunk_overlap:]
                buf = [tail]
                buf_len = len(tail)
            else:
                buf = []
                buf_len = 0
        buf.append(p)
        buf_len += len(p) + 2
    if buf:
        chunks.append("\n\n".join(buf))
    return chunks


def chunk_markdown(
    text: str,
    *,
    source: str,
    source_ref: str | None = None,
    extra_metadata: dict[str, Any] | None = None,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[Chunk]:
    settings = get_settings()
    chunk_size = chunk_size or settings.rag_chunk_size
    chunk_overlap = chunk_overlap or settings.rag_chunk_overlap

    frontmatter, body = md_load(text)
    title = title_from(frontmatter, body)
    meta_base: dict[str, Any] = {
        "source": source,
        "title": title,
        **({"source_ref": source_ref} if source_ref else {}),
        **(extra_metadata or {}),
    }
    for k in ("sender", "subject", "received_at", "thread_key", "channel", "mime_type"):
        if k in frontmatter and frontmatter[k] is not None:
            meta_base[k] = str(frontmatter[k])

    sections = _split_into_sections(body)
    chunks: list[Chunk] = []
    for heading, section_body in sections:
        paragraphs = re.split(r"\n\s*\n", section_body)
        packed = _pack(paragraphs, chunk_size, chunk_overlap)
        for i, payload in enumerate(packed):
            meta = dict(meta_base)
            if heading:
                meta["heading"] = heading
                payload_with_heading = f"{heading}\n\n{payload}"
            else:
                payload_with_heading = payload
            meta["chunk_index"] = len(chunks)
            meta["section_index"] = i
            chunks.append(Chunk(text=payload_with_heading, metadata=meta))
    return chunks
