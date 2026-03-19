"""Pre-injects memory + RAG snippets into every role's system prompt.

Kevin's plan: we don't trust the agent to remember to query memory. Before any `query()` fires, we
extract keywords + mentioned emails from the task context, call the memory retriever + RAG, and
inline the top hits as `<memory>` and `<institutional_context>` XML-ish blocks the model is used to
paying attention to.
"""

from __future__ import annotations

from typing import Any, Iterable, Optional

from ..logging import get_logger
from ..memory import retriever as mem_retriever
from ..rag.store import get_store

log = get_logger(__name__)


def _texts(task: dict[str, Any] | None, msg: dict[str, Any] | None, extra_text: str | None) -> list[str]:
    out: list[str] = []
    if task:
        for k in ("title", "rationale"):
            if task.get(k):
                out.append(str(task[k]))
        if task.get("input_json"):
            try:
                out.append(str(task["input_json"]))
            except Exception:
                pass
    if msg:
        for k in ("subject", "sender", "sender_display", "body_text"):
            if msg.get(k):
                out.append(str(msg[k]))
    if extra_text:
        out.append(extra_text)
    return out


def _fmt_notes(notes: list[dict[str, Any]]) -> str:
    if not notes:
        return ""
    lines = []
    for n in notes:
        pin = " [pinned]" if n.get("pinned") else ""
        imp = f" (importance={n.get('importance', 0)})"
        lines.append(f"- ({n['id']}){pin}{imp} {n.get('topic','')}: {n.get('content','')}")
    return "\n".join(lines)


def _fmt_people(people: list[dict[str, Any]]) -> str:
    if not people:
        return ""
    lines = []
    for p in people:
        extras = ", ".join(filter(None, [p.get("role"), p.get("org")]))
        lines.append(
            f"- {p.get('display_name') or p.get('canonical_email')} "
            f"<{p['canonical_email']}> importance={p.get('importance', 2)}"
            f"{(' — ' + extras) if extras else ''}"
            + (f"\n    note: {p['notes']}" if p.get("notes") else "")
        )
    return "\n".join(lines)


def _fmt_workflows(workflows: list[dict[str, Any]]) -> str:
    if not workflows:
        return ""
    lines = []
    for wf in workflows:
        lines.append(f"- {wf['name']}: {wf.get('description','')}")
        for hint in wf.get("trigger_hints", []):
            lines.append(f"    trigger: {hint}")
    return "\n".join(lines)


def _fmt_rag(hits: list[Any]) -> str:
    if not hits:
        return ""
    lines = []
    for h in hits:
        md = getattr(h, "metadata", {}) or {}
        label = md.get("title") or md.get("source_ref") or md.get("source", "")
        src = md.get("source", "")
        text = getattr(h, "text", "") or ""
        snippet = text.strip().replace("\n\n", " / ")[:400]
        lines.append(f"- [{src}] {label} — {snippet}")
    return "\n".join(lines)


def build_context_block(
    *,
    role: str,
    task: dict[str, Any] | None = None,
    message: dict[str, Any] | None = None,
    extra_text: str | None = None,
    memory_k: int = 8,
    rag_k: int = 5,
    rag_sources: Optional[Iterable[str]] = None,
) -> str:
    texts = _texts(task, message, extra_text)
    combined = " \n ".join(texts) if texts else ""
    keywords = mem_retriever.extract_keywords(combined)
    emails = mem_retriever.extract_emails(combined)

    notes = mem_retriever.retrieve_notes(keywords, limit=memory_k)
    people = mem_retriever.retrieve_people(emails, limit=memory_k)
    workflows = mem_retriever.retrieve_workflows(keywords, limit=4)

    rag_hits: list[Any] = []
    try:
        if combined.strip():
            rag_hits = get_store().query(
                combined[:2000],
                k=rag_k,
                sources=list(rag_sources) if rag_sources else None,
            )
    except Exception as e:  # pragma: no cover — RAG may be cold
        log.debug("rag query skipped (%s)", e)

    parts = [f"<context role=\"{role}\">"]
    mem_block = _fmt_notes(notes)
    ppl_block = _fmt_people(people)
    wf_block = _fmt_workflows(workflows)
    rag_block = _fmt_rag(rag_hits)

    if mem_block:
        parts.append(f"<memory_notes>\n{mem_block}\n</memory_notes>")
    if ppl_block:
        parts.append(f"<people>\n{ppl_block}\n</people>")
    if wf_block:
        parts.append(f"<workflows>\n{wf_block}\n</workflows>")
    if rag_block:
        parts.append(f"<institutional_context>\n{rag_block}\n</institutional_context>")
    if keywords:
        parts.append(f"<keywords>{', '.join(keywords)}</keywords>")

    parts.append("</context>")
    return "\n".join(parts)


def for_role(role: str, task: dict[str, Any] | None = None, **kwargs) -> str:
    return build_context_block(role=role, task=task, **kwargs)
