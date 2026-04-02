"""Memory MCP server.

Tools:
- `memory_read({query?, pinned?, tag?, limit?})`
- `memory_write({topic, content, tags?, related_person_ids?, pinned?, importance?, source_task_id?, source_message_id?})`
- `person_get({email_or_id})`
- `person_upsert({canonical_email, display_name?, role?, org?, notes?, aliases?, importance?})`
- `workflow_get({name_or_id})`
- `workflow_upsert({name, description?, trigger_hints?, steps?})`

Memory writes ALSO emit a `memory_written` side-effect for the audit log.
"""

from __future__ import annotations

from typing import Any

from app.logging import get_logger
from app.memory import store
from app.side_effects import recorder as sfx

log = get_logger("mcp.memory")


def main() -> None:
    try:
        from mcp.server.fastmcp import FastMCP  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("mcp package not installed") from e

    mcp = FastMCP("memory")

    @mcp.tool()
    def memory_read(
        query: str | None = None,
        pinned: bool | None = None,
        tag: str | None = None,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """List memory notes, optionally filtered."""
        return store.list_notes(query=query, pinned=pinned, tag=tag, limit=limit)

    @mcp.tool()
    def memory_write(
        topic: str,
        content: str,
        tags: list[str] | None = None,
        related_person_ids: list[str] | None = None,
        pinned: bool = False,
        importance: int = 2,
        source_task_id: str | None = None,
        source_message_id: str | None = None,
    ) -> dict[str, Any]:
        """Store a durable memory note."""
        note = store.write_note(
            topic=topic,
            content=content,
            tags=tags,
            related_person_ids=related_person_ids,
            pinned=pinned,
            importance=importance,
            source_task_id=source_task_id,
            source_message_id=source_message_id,
        )
        sfx.emit(
            kind="memory_written",
            summary=f"note: {topic}",
            payload={"memory_id": note["id"], "topic": topic, "pinned": pinned},
            task_id=source_task_id,
            reversible=True,
            undo_payload={"memory_id": note["id"]},
        )
        return note

    @mcp.tool()
    def person_get(email_or_id: str) -> dict[str, Any] | None:
        """Lookup a person by canonical email, alias, or id."""
        return store.get_person(email_or_id)

    @mcp.tool()
    def person_upsert(
        canonical_email: str,
        display_name: str | None = None,
        role: str | None = None,
        org: str | None = None,
        notes: str | None = None,
        aliases: list[str] | None = None,
        importance: int | None = None,
    ) -> dict[str, Any]:
        """Create or update a person record."""
        return store.upsert_person(
            canonical_email=canonical_email,
            display_name=display_name,
            role=role,
            org=org,
            notes=notes,
            aliases=aliases,
            importance=importance,
        )

    @mcp.tool()
    def workflow_get(name_or_id: str) -> dict[str, Any] | None:
        """Lookup a workflow record."""
        return store.get_workflow(name_or_id)

    @mcp.tool()
    def workflow_upsert(
        name: str,
        description: str | None = None,
        trigger_hints: list[str] | None = None,
        steps: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Create or update a workflow record."""
        return store.upsert_workflow(
            name=name,
            description=description,
            trigger_hints=trigger_hints,
            steps=steps,
        )

    mcp.run()


if __name__ == "__main__":  # pragma: no cover
    main()
