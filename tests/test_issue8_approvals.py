# tests/test_issue8_approvals.py
import pytest
from fastapi.testclient import TestClient

from api.main import create_app
from db.schema import WorkflowRun, WorkflowSignal, TaskRun, db_session


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


def test_get_tasks_returns_empty_for_new_workflow(client, app):
    wf_id = client.post("/workflows", json={"directive": "test", "workflow_type": "test"}).json()["id"]
    resp = client.get(f"/tasks?workflow_id={wf_id}")
    assert resp.status_code == 200
    assert resp.json() == []


def test_get_tasks_returns_task_rows(client, app):
    wf_id = client.post("/workflows", json={"directive": "t", "workflow_type": "t"}).json()["id"]
    sf = app.state.session_factory
    with db_session(sf) as s:
        s.add(TaskRun(
            workflow_run_id=wf_id, task_name="step1", assignee_id="agent1",
            state="PENDING", idempotency_key="k1",
        ))
    resp = client.get(f"/tasks?workflow_id={wf_id}")
    assert resp.status_code == 200
    tasks = resp.json()
    assert len(tasks) == 1
    assert tasks[0]["task_name"] == "step1"


def test_get_approvals_pending_empty(client):
    resp = client.get("/approvals/pending")
    assert resp.status_code == 200
    assert resp.json() == []


def test_approve_gate_resumes_workflow(client, app):
    wf_id = client.post("/workflows", json={"directive": "d", "workflow_type": "t"}).json()["id"]
    sf = app.state.session_factory

    with db_session(sf) as s:
        wf = s.query(WorkflowRun).filter_by(id=wf_id).first()
        wf.state = "AWAITING_APPROVAL"
        s.add(WorkflowSignal(
            workflow_run_id=wf_id,
            signal_type="approval",
            gate_id="gate_001",
            payload_json="{}",
            created_by="system",
        ))

    resp = client.post("/approvals/gate_001/approve")
    assert resp.status_code == 200
    data = resp.json()
    assert data["workflow_state"] == "RUNNING"
    assert data["consumed_at"] is not None


def test_reject_gate_cancels_workflow(client, app):
    wf_id = client.post("/workflows", json={"directive": "d", "workflow_type": "t"}).json()["id"]
    sf = app.state.session_factory

    with db_session(sf) as s:
        wf = s.query(WorkflowRun).filter_by(id=wf_id).first()
        wf.state = "AWAITING_APPROVAL"
        s.add(WorkflowSignal(
            workflow_run_id=wf_id,
            signal_type="approval",
            gate_id="gate_reject",
            payload_json="{}",
            created_by="system",
        ))

    resp = client.post("/approvals/gate_reject/reject")
    assert resp.status_code == 200
    assert resp.json()["workflow_state"] == "CANCELLED"
