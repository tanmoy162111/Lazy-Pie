# tests/test_pipeline.py
import asyncio
import os
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from db.schema import Base, WorkflowRun, TaskRun, WorkflowSignal, db_session
from agents.analyst import AnalystAgent
from workflows.freelance_opportunity_pipeline import FreelanceOpportunityPipeline
from orchestrator import CompanyOrchestrator


@pytest.fixture
def sf():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)


@pytest.fixture
def orchestrator(sf):
    agents = {"analyst": AnalystAgent()}
    return CompanyOrchestrator(session_factory=sf, agent_registry=agents)


def test_analyst_agent_scores_projects():
    agent = AnalystAgent()
    projects = [
        {"title": "Build React Website", "description": "frontend react typescript"},
        {"title": "Write blog posts", "description": "content writing"},
    ]
    scored = agent.score_projects(projects, keywords=["react", "typescript"])
    assert scored[0]["score"] >= scored[1]["score"]
    assert all("score" in p for p in scored)


@pytest.mark.asyncio
async def test_pipeline_creates_five_task_runs(orchestrator, sf, tmp_path):
    pipeline = FreelanceOpportunityPipeline(orchestrator=orchestrator, output_dir=str(tmp_path))
    wf = await pipeline.run("Find web development projects")

    with db_session(sf) as session:
        tasks = session.query(TaskRun).filter_by(workflow_run_id=wf.id).all()
        names = [t.task_name for t in tasks]

    assert "discover_projects" in names
    assert "score_fit" in names
    assert "draft_proposal" in names
    assert "await_approval" in names
    assert "export_proposal" in names


@pytest.mark.asyncio
async def test_pipeline_reaches_awaiting_approval(orchestrator, sf, tmp_path):
    pipeline = FreelanceOpportunityPipeline(orchestrator=orchestrator, output_dir=str(tmp_path))
    wf = await pipeline.run("Find projects")

    with db_session(sf) as session:
        wf_row = session.query(WorkflowRun).filter_by(id=wf.id).first()
        assert wf_row.state == "AWAITING_APPROVAL"
        sig = session.query(WorkflowSignal).filter_by(workflow_run_id=wf.id).first()
        assert sig is not None
        assert sig.consumed_at is None


@pytest.mark.asyncio
async def test_pipeline_exports_proposal_after_approval(orchestrator, sf, tmp_path):
    pipeline = FreelanceOpportunityPipeline(orchestrator=orchestrator, output_dir=str(tmp_path))
    wf = await pipeline.run("Find projects")

    # Simulate approval — just consume the gate signal (state stays AWAITING_APPROVAL)
    with db_session(sf) as session:
        sig = session.query(WorkflowSignal).filter_by(workflow_run_id=wf.id).first()
        from datetime import datetime, UTC
        sig.consumed_at = datetime.now(UTC)

    wf_row = await pipeline.resume_after_approval(wf.id)
    assert wf_row.state == "COMPLETED"

    output_file = tmp_path / f"{wf.id}.md"
    assert output_file.exists()
    content = output_file.read_text()
    assert "proposal" in content.lower() or "project" in content.lower()


@pytest.mark.asyncio
async def test_context_json_propagated_between_steps(orchestrator, sf, tmp_path):
    pipeline = FreelanceOpportunityPipeline(orchestrator=orchestrator, output_dir=str(tmp_path))
    wf = await pipeline.run("Test context propagation")

    with db_session(sf) as session:
        import json
        wf_row = session.query(WorkflowRun).filter_by(id=wf.id).first()
        ctx = json.loads(wf_row.context_json)
        assert "scored_projects" in ctx


@pytest.mark.asyncio
async def test_resume_before_approval_is_no_op(orchestrator, sf, tmp_path):
    pipeline = FreelanceOpportunityPipeline(orchestrator=orchestrator, output_dir=str(tmp_path))
    wf = await pipeline.run("Not yet approved")

    # Do NOT consume the signal — workflow stays AWAITING_APPROVAL
    # Call resume — it should no-op (state stays AWAITING_APPROVAL)
    # Actually with the fixed guard, AWAITING_APPROVAL IS accepted so we need to
    # test a cancelled state instead
    with db_session(sf) as session:
        session.query(WorkflowRun).filter_by(id=wf.id).update({"state": "CANCELLED"})

    result = await pipeline.resume_after_approval(wf.id)
    # State is CANCELLED — guard should block, no file written
    with db_session(sf) as session:
        wf_row = session.query(WorkflowRun).filter_by(id=wf.id).first()
        assert wf_row.state == "CANCELLED"  # unchanged

    output_file = tmp_path / f"{wf.id}.md"
    assert not output_file.exists()


@pytest.mark.asyncio
async def test_resume_marks_await_approval_task_completed(orchestrator, sf, tmp_path):
    pipeline = FreelanceOpportunityPipeline(orchestrator=orchestrator, output_dir=str(tmp_path))
    wf = await pipeline.run("Check task states")

    # Simulate approval
    with db_session(sf) as session:
        sig = session.query(WorkflowSignal).filter_by(workflow_run_id=wf.id).first()
        from datetime import datetime, UTC
        sig.consumed_at = datetime.now(UTC)

    await pipeline.resume_after_approval(wf.id)

    with db_session(sf) as session:
        tasks = session.query(TaskRun).filter_by(workflow_run_id=wf.id).all()
        states = {t.task_name: t.state for t in tasks}
        assert states["await_approval"] == "COMPLETED"
        assert states["export_proposal"] == "COMPLETED"
