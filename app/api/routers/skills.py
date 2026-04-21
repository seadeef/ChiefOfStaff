"""Skills router — list skills, view SKILL.md, patch frontmatter, run, delete."""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException

from ...skills import loader as skill_loader
from ...utils.markdown import dump as md_dump
from ...worker.task_pump import enqueue_scheduled
from ..deps import AuthDep
from ..schemas import SkillPatchIn

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get("")
def list_skills(_auth: str = AuthDep) -> dict:
    return {"items": skill_loader.get_registry()}


@router.get("/{slug}")
def get_skill(slug: str, _auth: str = AuthDep) -> dict:
    s = skill_loader.get(slug)
    if not s:
        raise HTTPException(status_code=404, detail="skill not found")
    links = skill_loader.get_with_links(slug) or {}
    return {
        "slug": s.slug,
        "path": str(s.path),
        "frontmatter": s.frontmatter,
        "body": s.body,
        "source": s.source,
        "uses": list(s.uses_skills),
        "used_by": list(links.get("used_by", [])),
    }


@router.patch("/{slug}")
def patch_skill(slug: str, body: SkillPatchIn, _auth: str = AuthDep) -> dict:
    s = skill_loader.get(slug)
    if not s:
        raise HTTPException(status_code=404, detail="skill not found")
    fm = dict(s.frontmatter)
    fm.update(body.frontmatter or {})
    new_body = body.body if body.body is not None else s.body
    Path(s.path).write_text(md_dump(fm, new_body), encoding="utf-8")
    skill_loader.sync_from_disk()
    return {"ok": True, "slug": slug}


@router.delete("/{slug}")
def delete_skill(slug: str, _auth: str = AuthDep) -> dict:
    s = skill_loader.get(slug)
    if not s:
        raise HTTPException(status_code=404, detail="skill not found")
    if s.source == "builtin":
        raise HTTPException(status_code=400, detail="built-in skills cannot be deleted")
    skill_loader.delete_on_disk(slug)
    skill_loader.sync_from_disk()
    return {"ok": True}


@router.post("/{slug}/run")
def run_skill(slug: str, _auth: str = AuthDep) -> dict:
    task_id = enqueue_scheduled(slug)
    if not task_id:
        raise HTTPException(status_code=404, detail="skill not found")
    return {"task_id": task_id}
