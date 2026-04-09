"""Simple health + info endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from ... import __version__
from ...config import get_settings
from ...rag.store import get_store
from ...skills.loader import get_registry

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"ok": True, "version": __version__}


@router.get("/info")
def info() -> dict:
    settings = get_settings()
    try:
        rag_count = get_store().count()
    except Exception:
        rag_count = 0
    return {
        "user": {"email": settings.user_email, "name": settings.user_name, "tz": settings.user_tz},
        "rag_chunks": rag_count,
        "skill_count": len(get_registry()),
        "models": {
            "default": settings.model_default,
            "planner_hi": settings.model_planner_hi,
            "synth": settings.model_synth,
            "chat": settings.model_chat,
        },
    }
