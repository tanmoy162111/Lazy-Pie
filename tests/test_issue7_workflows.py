# tests/test_issue7_workflows.py
import pytest
from fastapi.testclient import TestClient

from api.main import create_app


@pytest.fixture
def client():
    app = create_app(db_path=":memory:")
    with TestClient(app) as c:
        yield c


def test_post_workflows_creates_pending_workflow(client):
    resp = client.post("/workflows", json={"directive": "find projects", "workflow_type": "freelance"})
    assert resp.status_code == 201
    data = resp.json()
    assert data["state"] == "PENDING"
    assert "id" in data


def test_get_workflows_filters_by_state(client):
    client.post("/workflows", json={"directive": "test1", "workflow_type": "test"})
    resp = client.get("/workflows?state=PENDING")
    assert resp.status_code == 200
    workflows = resp.json()
    assert len(workflows) >= 1
    assert all(w["state"] == "PENDING" for w in workflows)


def test_get_workflow_by_id_returns_detail(client):
    resp = client.post("/workflows", json={"directive": "detail test", "workflow_type": "test"})
    wf_id = resp.json()["id"]

    detail = client.get(f"/workflows/{wf_id}")
    assert detail.status_code == 200
    data = detail.json()
    assert data["id"] == wf_id
    assert "tasks" in data


def test_cancel_workflow(client):
    resp = client.post("/workflows", json={"directive": "to cancel", "workflow_type": "test"})
    wf_id = resp.json()["id"]

    cancel = client.post(f"/workflows/{wf_id}/cancel")
    assert cancel.status_code == 200
    assert cancel.json()["state"] == "CANCELLED"


def test_post_directives_creates_workflow(client):
    resp = client.post("/directives", json={"content": "do the thing", "thread_id": "t1"})
    assert resp.status_code == 201
    data = resp.json()
    assert "workflow_id" in data
    assert data["workflow_id"] is not None
    assert data["status"] == "PENDING"
