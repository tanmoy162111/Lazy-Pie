# tests/test_e2e_pipeline.py
import asyncio
import json
import tracemalloc
import pytest
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db.schema import Base, WorkflowRun, TaskRun, WorkflowSignal, AgentEvent, db_session
from orchestrator import CompanyOrchestrator
from agents.analyst import AnalystAgent
from workflows.freelance_opportunity_pipeline import FreelanceOpportunityPipeline


def _make_db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


@pytest.mark.asyncio
async def test_full_pipeline_completes(tmp_path):
    sf = _make_db()
    agents = {"analyst": AnalystAgent()}
    orch = CompanyOrchestrator(session_factory=sf, agent_registry=agents)
    pipeline = FreelanceOpportunityPipeline(orchestrator=orch, output_dir=str(tmp_path))

    wf = await pipeline.run("Find web development projects and prepare proposals")

    # Should be AWAITING_APPROVAL (step 4)
    with db_session(sf) as s:
        wf_row = s.query(WorkflowRun).filter_by(id=wf.id).first()
        assert wf_row.state == "AWAITING_APPROVAL"
        tasks = s.query(TaskRun).filter_by(workflow_run_id=wf.id).all()
        assert len(tasks) == 5

    # Grant approval — consume the signal (workflow stays AWAITING_APPROVAL, resume accepts it)
    with db_session(sf) as s:
        sig = s.query(WorkflowSignal).filter_by(workflow_run_id=wf.id).first()
        from datetime import datetime, UTC
        sig.consumed_at = datetime.now(UTC)

    completed_wf = await pipeline.resume_after_approval(wf.id)
    assert completed_wf.state == "COMPLETED"

    output_file = Path(tmp_path) / f"{wf.id}.md"
    assert output_file.exists()


@pytest.mark.asyncio
async def test_restart_resumes_from_last_completed_step(tmp_path):
    sf = _make_db()
    agents = {"analyst": AnalystAgent()}

    # Run pipeline up to step 3 (approval pending)
    orch1 = CompanyOrchestrator(session_factory=sf, agent_registry=agents)
    pipeline1 = FreelanceOpportunityPipeline(orchestrator=orch1, output_dir=str(tmp_path))
    wf = await pipeline1.run("restart test")

    wf_id = wf.id

    # Simulate restart: fresh orchestrator against same DB
    orch2 = CompanyOrchestrator(session_factory=sf, agent_registry=agents)
    await orch2.resume_incomplete_workflows()

    # Workflow should still be AWAITING_APPROVAL (not back to PENDING)
    # resume_incomplete_workflows only touches RUNNING/PENDING workflows — AWAITING_APPROVAL is left alone
    with db_session(sf) as s:
        wf_row = s.query(WorkflowRun).filter_by(id=wf_id).first()
        assert wf_row.state == "AWAITING_APPROVAL"

        # Steps 1-3 still COMPLETED (not reset)
        completed = s.query(TaskRun).filter_by(
            workflow_run_id=wf_id, state="COMPLETED"
        ).count()
        assert completed == 3


@pytest.mark.asyncio
async def test_idempotency_key_prevents_double_export(tmp_path):
    sf = _make_db()
    agents = {"analyst": AnalystAgent()}
    orch = CompanyOrchestrator(session_factory=sf, agent_registry=agents)
    pipeline = FreelanceOpportunityPipeline(orchestrator=orch, output_dir=str(tmp_path))

    wf = await pipeline.run("idempotency test")

    with db_session(sf) as s:
        sig = s.query(WorkflowSignal).filter_by(workflow_run_id=wf.id).first()
        from datetime import datetime, UTC
        sig.consumed_at = datetime.now(UTC)

    # Resume twice — second call should be a no-op (workflow already COMPLETED)
    await pipeline.resume_after_approval(wf.id)
    await pipeline.resume_after_approval(wf.id)  # second call — already COMPLETED

    output_files = list(Path(tmp_path).glob(f"{wf.id}*.md"))
    assert len(output_files) == 1  # exactly one file written


@pytest.mark.asyncio
async def test_semaphore_limits_concurrent_llm_calls():
    sf = _make_db()
    agents = {"analyst": AnalystAgent()}
    orch = CompanyOrchestrator(session_factory=sf, agent_registry=agents)

    concurrent_log = []

    async def fake_call(i):
        async with orch._llm_semaphore:
            concurrent_log.append(("start", i))
            await asyncio.sleep(0.05)
            concurrent_log.append(("end", i))

    await asyncio.gather(*[fake_call(i) for i in range(5)])

    # Verify max concurrency never exceeded 2
    active = 0
    peak = 0
    for kind, _ in concurrent_log:
        if kind == "start":
            active += 1
            peak = max(peak, active)
        else:
            active -= 1
    assert peak <= 2


@pytest.mark.asyncio
async def test_peak_memory_under_2gb(tmp_path):
    tracemalloc.start()
    snapshot_before = tracemalloc.take_snapshot()

    sf = _make_db()
    agents = {"analyst": AnalystAgent()}
    orch = CompanyOrchestrator(session_factory=sf, agent_registry=agents)
    pipeline = FreelanceOpportunityPipeline(orchestrator=orch, output_dir=str(tmp_path))
    wf = await pipeline.run("memory test")

    snapshot_after = tracemalloc.take_snapshot()
    tracemalloc.stop()

    stats = snapshot_after.compare_to(snapshot_before, "lineno")
    total_bytes = sum(s.size_diff for s in stats if s.size_diff > 0)
    two_gb = 2 * 1024 * 1024 * 1024
    assert total_bytes < two_gb, f"Memory delta {total_bytes / 1e6:.1f} MB exceeds 2GB budget"
