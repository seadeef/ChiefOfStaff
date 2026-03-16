"""Markdown-with-frontmatter helpers.

Used by the ingest writers (`ingest/markdown_writer.py`) and the RAG chunker. We treat the frontmatter
as the canonical structured payload and the body as the free-text document.
"""

from __future__ import annotations

import re
from io import StringIO
from typing import Any

import yaml

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?", re.DOTALL)


def dump(frontmatter: dict[str, Any], body: str) -> str:
    out = StringIO()
    out.write("---\n")
    yaml.safe_dump(frontmatter, out, sort_keys=False, allow_unicode=True, default_flow_style=False)
    out.write("---\n")
    out.write(body.rstrip())
    out.write("\n")
    return out.getvalue()


def load(text: str) -> tuple[dict[str, Any], str]:
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    try:
        fm = yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        fm = {}
    body = text[m.end():]
    if not isinstance(fm, dict):
        fm = {"_raw_frontmatter": fm}
    return fm, body


def title_from(fm: dict[str, Any], body: str) -> str:
    for k in ("title", "subject", "name"):
        if fm.get(k):
            return str(fm[k])
    for line in body.splitlines():
        if line.startswith("# "):
            return line.removeprefix("# ").strip()
    return body.strip().splitlines()[0][:80] if body.strip() else "(untitled)"
