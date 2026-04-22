"""Skill loader: reads SKILL.md, fires schedule callbacks, persists uses/used_by."""

from __future__ import annotations

from pathlib import Path

from app.utils.markdown import dump as md_dump


def _write_skill(root: Path, slug: str, fm: dict, body: str) -> Path:
    folder = root / slug
    folder.mkdir(parents=True, exist_ok=True)
    skill_file = folder / "SKILL.md"
    skill_file.write_text(md_dump(fm, body), encoding="utf-8")
    return skill_file


def test_sync_persists_schedule_and_composition(db_tempfile, skills_tempdir):
    from app.db.engine import session_scope
    from app.db.models import SkillRegistry
    from app.skills import loader as sl

    fires: list[dict] = []
    sl._schedule_callbacks.clear()
    sl._delete_callbacks.clear()
    sl.on_schedule_change(lambda row: fires.append(row))

    _write_skill(
        skills_tempdir,
        "child-skill",
        {
            "name": "child-skill",
            "description": "a leaf",
            "allowed_tools": ["rag_query"],
        },
        "child body",
    )
    _write_skill(
        skills_tempdir,
        "parent-skill",
        {
            "name": "parent-skill",
            "description": "composes child",
            "schedule": "* * * * *",
            "uses_skills": ["child-skill"],
            "allowed_tools": ["memory_read"],
        },
        "parent body",
    )

    sl.sync_from_disk()

    with session_scope() as db:
        rows = {r.slug: r for r in db.query(SkillRegistry).all()}
        assert set(rows) == {"child-skill", "parent-skill"}
        parent = rows["parent-skill"]
        assert parent.schedule_cron == "* * * * *"
        assert list(parent.uses_skills_json or []) == ["child-skill"]
        assert parent.last_error is None

    slugs_fired = [f["slug"] for f in fires]
    assert "parent-skill" in slugs_fired  # schedule callback fired

    # reverse index via get_with_links
    child_links = sl.get_with_links("child-skill")
    assert child_links is not None
    assert child_links["used_by"] == ["parent-skill"]
    assert child_links["uses"] == []

    parent_links = sl.get_with_links("parent-skill")
    assert parent_links is not None
    assert parent_links["uses"] == ["child-skill"]
    assert parent_links["used_by"] == []


def test_sync_records_error_when_child_missing(db_tempfile, skills_tempdir):
    from app.db.engine import session_scope
    from app.db.models import SkillRegistry
    from app.skills import loader as sl

    sl._schedule_callbacks.clear()
    sl._delete_callbacks.clear()

    _write_skill(
        skills_tempdir,
        "orphan-parent",
        {
            "name": "orphan-parent",
            "description": "references a missing child",
            "uses_skills": ["does-not-exist"],
        },
        "body",
    )

    sl.sync_from_disk()
    with session_scope() as db:
        row = db.query(SkillRegistry).filter(SkillRegistry.slug == "orphan-parent").one()
        assert row.last_error is not None
        assert "does-not-exist" in row.last_error


def test_delete_callback_fires_when_skill_removed(db_tempfile, skills_tempdir):
    from app.skills import loader as sl

    sl._schedule_callbacks.clear()
    sl._delete_callbacks.clear()
    deleted: list[str] = []
    sl.on_delete(lambda slug: deleted.append(slug))

    _write_skill(skills_tempdir, "temp-skill", {"name": "temp-skill", "description": "x"}, "b")
    sl.sync_from_disk()
    (skills_tempdir / "temp-skill" / "SKILL.md").unlink()
    (skills_tempdir / "temp-skill").rmdir()
    sl.sync_from_disk()
    assert deleted == ["temp-skill"]
