"""Tasks router: health, create, list by state group, patch, cancel."""

from __future__ import annotations


def _client(db_tempfile):
    from fastapi.testclient import TestClient

    from app.api.app import create_app

    app = create_app()
    return TestClient(app)


def test_health_and_task_lifecycle(db_tempfile):
    client = _client(db_tempfile)
    headers = {"x-api-key": "test-key"}

    r = client.get("/health")
    assert r.status_code == 200
    assert r.json().get("ok") is True

    r = client.post("/tasks", json={"title": "Do X", "rationale": "because"}, headers=headers)
    assert r.status_code == 200, r.text
    task = r.json()
    task_id = task["id"]
    assert task["state"] == "PENDING"

    r = client.get("/tasks?state=review", headers=headers)
    assert r.status_code == 200
    ids = [t["id"] for t in r.json()["items"]]
    assert task_id in ids

    r = client.patch(f"/tasks/{task_id}", json={"priority": 5}, headers=headers)
    assert r.status_code == 200
    assert r.json()["priority"] == 5

    r = client.post(f"/tasks/{task_id}/cancel", headers=headers)
    assert r.status_code == 200
    assert r.json()["state"] == "CANCELLED"


def test_auth_required(db_tempfile):
    client = _client(db_tempfile)
    r = client.get("/tasks")
    assert r.status_code == 401

    r = client.get("/tasks?api_key=test-key")
    assert r.status_code == 200
