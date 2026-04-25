# tests/test_issue6_notification.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db.schema import init_db, Base, WorkflowSignal, db_session
from services.notification_service import BoardNotificationService


@pytest.fixture
def sf():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


def _make_workflow(sf):
    from db.schema import WorkflowRun
    with db_session(sf) as s:
        wf = WorkflowRun(workflow_type="test", state="AWAITING_APPROVAL", triggered_by="board")
        s.add(wf)
        s.flush()
        return wf.id


@pytest.mark.asyncio
async def test_request_approval_writes_signal_row(sf):
    wf_id = _make_workflow(sf)
    svc = BoardNotificationService(session_factory=sf)

    await svc.request_approval(
        workflow_run_id=wf_id,
        gate_id="gate_test_1",
        payload={"proposal": "draft text"},
    )

    with db_session(sf) as s:
        sig = s.query(WorkflowSignal).filter_by(gate_id="gate_test_1").first()
        assert sig is not None
        assert sig.signal_type == "approval"
        assert sig.consumed_at is None


@pytest.mark.asyncio
async def test_approval_survives_restart(sf):
    wf_id = _make_workflow(sf)
    svc1 = BoardNotificationService(session_factory=sf)
    await svc1.request_approval(wf_id, "gate_restart", {"x": 1})

    # Simulate restart by creating a fresh service instance
    svc2 = BoardNotificationService(session_factory=sf)
    pending = svc2.get_pending_approvals()

    assert any(p["gate_id"] == "gate_restart" for p in pending)


@pytest.mark.asyncio
async def test_approve_item_sets_consumed_at(sf):
    wf_id = _make_workflow(sf)
    svc = BoardNotificationService(session_factory=sf)
    await svc.request_approval(wf_id, "gate_approve", {"x": 1})

    result = await svc.approve_item("gate_approve")

    assert result["consumed_at"] is not None
    with db_session(sf) as s:
        sig = s.query(WorkflowSignal).filter_by(gate_id="gate_approve").first()
        assert sig.consumed_at is not None


@pytest.mark.asyncio
async def test_no_in_memory_pending_approvals_list(sf):
    svc = BoardNotificationService(session_factory=sf)
    assert not hasattr(svc, "_pending_approvals")
