# tests/test_issue0_workflow_completion.py
import hashlib
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from agents.base import TaskResult
from db.schema import Base, TaskRun, WorkflowRun, db_session, init_db
from orchestrator.company_orchestrator import CompanyOrchestrator


@pytest.fixture
def sf():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    init_db(engine)
    return sessionmaker(bind=engine)


@pytest.fixture
def orc(sf):
    return CompanyOrchestrator(session_factory=sf, agent_registry={})


def _ikey(seed: str) -> str:
    return hashlib.sha256(seed.encode()).hexdigest()[:32]


def _make_workflow(sf, state: str = "RUNNING", n_tasks: int = 2):
    with db_session(sf) as session:
        wf = WorkflowRun(workflow_type="test", state=state, triggered_by="test")
        session.add(wf)
        session.flush()
        task_ids = []
        for i in range(n_tasks):
            t = TaskRun(
                workflow_run_id=wf.id,
                task_name=f"step{i}",
                assignee_id="test",
                state="RUNNING",
                idempotency_key=_ikey(f"{wf.id}:{i}"),
            )
            session.add(t)
            session.flush()
            task_ids.append(t.id)
        return wf.id, task_ids


async def test_workflow_completed_when_all_tasks_succeed(orc, sf):
    wf_id, (t1, t2) = _make_workflow(sf)

    await orc.handle_result(t1, TaskResult(task_id=t1, success=True, output={"x": 1}))
    await orc.handle_result(t2, TaskResult(task_id=t2, success=True, output={"y": 2}))

    with db_session(sf) as session:
        wf = session.query(WorkflowRun).filter_by(id=wf_id).first()
        assert wf.state == "COMPLETED"


async def test_workflow_stays_running_until_last_task(orc, sf):
    wf_id, (t1, t2) = _make_workflow(sf)

    await orc.handle_result(t1, TaskResult(task_id=t1, success=True))

    with db_session(sf) as session:
        wf = session.query(WorkflowRun).filter_by(id=wf_id).first()
        assert wf.state == "RUNNING"   # t2 still RUNNING → not complete yet


async def test_workflow_stays_failed_not_overwritten(orc, sf):
    wf_id, (t1, t2) = _make_workflow(sf)
    # exhaust retries on t1
    with db_session(sf) as session:
        session.query(TaskRun).filter_by(id=t1).update({"max_attempts": 1, "attempt_number": 0})

    await orc.handle_result(t1, TaskResult(task_id=t1, success=False, error="boom"))
    await orc.handle_result(t2, TaskResult(task_id=t2, success=True))

    with db_session(sf) as session:
        wf = session.query(WorkflowRun).filter_by(id=wf_id).first()
        assert wf.state == "FAILED"   # failed task marked wf FAILED; success later doesn't fix it


async def test_awaiting_approval_state_not_overwritten(orc, sf):
    wf_id, (t1,) = _make_workflow(sf, state="AWAITING_APPROVAL", n_tasks=1)

    await orc.handle_result(t1, TaskResult(task_id=t1, success=True))

    with db_session(sf) as session:
        wf = session.query(WorkflowRun).filter_by(id=wf_id).first()
        assert wf.state == "AWAITING_APPROVAL"   # guard: approval pending, don't overwrite
