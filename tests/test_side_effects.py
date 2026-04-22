"""Side-effects: emit, list, undo (supported + unsupported)."""

from __future__ import annotations

import pytest


def test_emit_and_list(db_tempfile):
    from app.side_effects import recorder

    recorder.emit(kind="email_sent", summary="x", reversible=False)
    rows = recorder.list_effects(kind="email_sent")
    assert any(r["summary"] == "x" for r in rows)


def test_undo_for_reversible_kind(db_tempfile):
    from app.side_effects import recorder, undo

    sid = recorder.emit(
        kind="event_created",
        summary="test event",
        reversible=True,
        undo_payload={"event_id": "evt123"},
    )
    out = undo.undo(sid)
    assert out["ok"] is True
    assert out["undo_result"]["kind"] == "event_delete_requested"

    # second call is idempotent
    out2 = undo.undo(sid)
    assert out2["ok"] is True


def test_undo_raises_for_unsupported(db_tempfile):
    from app.side_effects import recorder, undo

    sid = recorder.emit(kind="imessage_sent", summary="text", reversible=False)
    with pytest.raises(undo.UndoNotSupported):
        undo.undo(sid)
