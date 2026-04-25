# tests/test_orchestrator.py
import asyncio
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db.schema import init_db, WorkflowRun, TaskRun, AgentEvent, Base
from orchestrator.company_orchestrator import CompanyOrchestrator
from agents.base import BaseAgent, Task, TaskResult


class MockAgent(BaseAgent):
    def __init__(self, agent_id="mock_agent"):
        super().__init__(agent_id=agent_id, name="Mock", role="mock")

    async def _execute(self, task: Task):
        return {"done": True}


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    sf = sessionmaker(bind=engine)
    return sf


@pytest.fixture
def orchestrator(db):
    agents = {"mock_agent": MockAgent()}
    return CompanyOrchestrator(session_factory=db, agent_registry=agents)


@pytest.mark.asyncio
async def test_create_workflow_returns_pending_row(orchestrator, db):
    wf = await orchestrator.create_workflow(
        workflow_type="test_wf",
        directive="do something",
        triggered_by="board",
    )
    assert wf.id is not None
    assert wf.state == "PENDING"

    with db() as session:
        row = session.query(WorkflowRun).filter_by(id=wf.id).first()
        assert row.state == "PENDING"
        event = session.query(AgentEvent).filter_by(event_type="workflow.created").first()
        assert event is not None


@pytest.mark.asyncio
async def test_dispatch_next_task_atomic_claim(orchestrator, db):
    from db.schema import db_session
    wf = await orchestrator.create_workflow("test_wf", "go", "board")

    with db_session(db) as session:
        session.add(TaskRun(
            workflow_run_id=wf.id,
            task_name="step1",
            assignee_id="mock_agent",
            state="PENDING",
            idempotency_key="key_step1_0",
        ))

    task = await orchestrator.dispatch_next_task(wf.id)
    assert task is not None
    assert task.state == "RUNNING"

    # Second claim must return None (already claimed)
    none_task = await orchestrator.dispatch_next_task(wf.id)
    assert none_task is None


@pytest.mark.asyncio
async def test_dispatch_returns_none_when_no_tasks(orchestrator, db):
    wf = await orchestrator.create_workflow("test_wf", "go", "board")
    result = await orchestrator.dispatch_next_task(wf.id)
    assert result is None


@pytest.mark.asyncio
async def test_handle_result_completes_task(orchestrator, db):
    from db.schema import db_session
    wf = await orchestrator.create_workflow("test_wf", "go", "board")

    with db_session(db) as session:
        t = TaskRun(
            workflow_run_id=wf.id,
            task_name="step1",
            assignee_id="mock_agent",
            state="RUNNING",
            idempotency_key="key_step1_0",
        )
        session.add(t)
        session.flush()
        task_id = t.id

    result = TaskResult(task_id=task_id, success=True, output={"x": 1})
    await orchestrator.handle_result(task_id, result)

    with db_session(db) as session:
        task = session.get(TaskRun, task_id)
        assert task.state == "COMPLETED"
        event = session.query(AgentEvent).filter_by(event_type="task.completed").first()
        assert event is not None


@pytest.mark.asyncio
async def test_handle_result_failed_sets_retry(orchestrator, db):
    from db.schema import db_session
    wf = await orchestrator.create_workflow("test_wf", "go", "board")

    with db_session(db) as session:
        t = TaskRun(
            workflow_run_id=wf.id,
            task_name="step1",
            assignee_id="mock_agent",
            state="RUNNING",
            attempt_number=0,
            max_attempts=3,
            idempotency_key="key_step1_0",
        )
        session.add(t)
        session.flush()
        task_id = t.id

    result = TaskResult(task_id=task_id, success=False, error="timeout")
    await orchestrator.handle_result(task_id, result)

    with db_session(db) as session:
        task = session.get(TaskRun, task_id)
        assert task.state == "RETRY"


@pytest.mark.asyncio
async def test_resume_incomplete_workflows_requeues_tasks(orchestrator, db):
    from db.schema import db_session
    wf = await orchestrator.create_workflow("test_wf", "go", "board")

    with db_session(db) as session:
        session.query(WorkflowRun).filter_by(id=wf.id).update({"state": "RUNNING"})
        session.add(TaskRun(
            workflow_run_id=wf.id,
            task_name="lost_step",
            assignee_id="mock_agent",
            state="PENDING",
            idempotency_key="key_lost_0",
        ))
        session.add(TaskRun(
            workflow_run_id=wf.id,
            task_name="orphaned_step",
            assignee_id="mock_agent",
            state="RUNNING",
            worker_id="dead_worker",
            idempotency_key="key_orphaned_0",
        ))

    await orchestrator.resume_incomplete_workflows()

    with db_session(db) as session:
        tasks = session.query(TaskRun).filter_by(workflow_run_id=wf.id).all()
        states = {t.task_name: t.state for t in tasks}
        assert states["lost_step"] == "PENDING"      # was PENDING, stays PENDING
        assert states["orphaned_step"] == "PENDING"  # was RUNNING, reset to PENDING
        # Confirm worker_id was cleared
        orphaned = session.query(TaskRun).filter_by(task_name="orphaned_step").first()
        assert orphaned.worker_id is None


@pytest.mark.asyncio
async def test_llm_semaphore_limits_concurrent_calls(orchestrator):
    call_log = []

    async def fake_llm_work(label):
        call_log.append(("start", label))
        await asyncio.sleep(0.05)
        call_log.append(("end", label))

    async def guarded(label):
        async with orchestrator._llm_semaphore:
            await fake_llm_work(label)

    await asyncio.gather(*[guarded(i) for i in range(5)])

    # Verify no more than 2 "start" events occurred before any "end"
    concurrent = 0
    max_concurrent = 0
    for kind, _ in call_log:
        if kind == "start":
            concurrent += 1
            max_concurrent = max(max_concurrent, concurrent)
        else:
            concurrent -= 1
    assert max_concurrent <= 2
