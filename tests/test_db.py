import pytest
from datetime import datetime
from sqlalchemy.orm import sessionmaker
from db.schema import (
    Base, Agent, Department, Project, Proposal, Skill, LearningLog, DirectiveRecord, Message,
    AgentStatus, ProjectStatus, ProposalStatus, get_engine, get_session, init_db
)


@pytest.fixture
def engine():
    e = get_engine(":memory:")
    Base.metadata.create_all(e)
    return e


@pytest.fixture
def session(engine):
    Session = sessionmaker(bind=engine)
    s = Session()
    yield s
    s.close()


class TestDepartment:
    def test_create_department(self, session):
        dept = Department(name="Engineering")
        session.add(dept)
        session.commit()
        
        assert dept.id is not None
        assert dept.name == "Engineering"
        assert dept.created_at is not None
    
    def test_department_hierarchy(self, session):
        parent = Department(name="Company")
        session.add(parent)
        session.commit()
        
        child = Department(name="Engineering", parent_department_id=parent.id)
        session.add(child)
        session.commit()
        
        assert child.parent_department_id == parent.id


class TestAgent:
    def test_create_agent(self, session):
        dept = Department(name="Engineering")
        session.add(dept)
        session.commit()
        
        agent = Agent(
            agent_id="engineering.lead",
            name="Engineering Lead",
            role="lead",
            department_id=dept.id
        )
        session.add(agent)
        session.commit()
        
        assert agent.id is not None
        assert agent.agent_id == "engineering.lead"
        assert agent.status == AgentStatus.IDLE
    
    def test_agent_manager_relationship(self, session):
        dept = Department(name="Engineering")
        session.add(dept)
        session.commit()
        
        manager = Agent(
            agent_id="engineering.lead",
            name="Engineering Lead",
            role="lead",
            department_id=dept.id
        )
        session.add(manager)
        session.commit()
        
        report = Agent(
            agent_id="engineering.senior",
            name="Senior Engineer",
            role="senior",
            department_id=dept.id,
            manager_id=manager.id
        )
        session.add(report)
        session.commit()
        
        assert report.manager_id == manager.id
        assert report.id in [s.id for s in report.manager.subordinates]


class TestProject:
    def test_create_project(self, session):
        project = Project(
            title="Build a website",
            platform="upwork",
            url="https://upwork.com/jobs/123",
            budget="$500-1000",
            skills_required=["React", "Node.js"]
        )
        session.add(project)
        session.commit()
        
        assert project.id is not None
        assert project.title == "Build a website"
        assert project.status == ProjectStatus.DISCOVERED


class TestProposal:
    def test_create_proposal(self, session):
        project = Project(
            title="Build a website",
            platform="upwork",
            budget="$500-1000"
        )
        session.add(project)
        session.commit()
        
        proposal = Proposal(
            project_id=project.id,
            content="We can build this for you...",
            status=ProposalStatus.DRAFT
        )
        session.add(proposal)
        session.commit()
        
        assert proposal.id is not None
        assert proposal.content == "We can build this for you..."
        assert proposal.status == ProposalStatus.DRAFT


class TestSkill:
    def test_create_skill(self, session):
        skill = Skill(
            name="web_development",
            description="Build websites",
            category="technical"
        )
        session.add(skill)
        session.commit()
        
        assert skill.id is not None
        assert skill.name == "web_development"


class TestLearningLog:
    def test_create_learning_log(self, session):
        dept = Department(name="Engineering")
        session.add(dept)
        session.commit()
        
        agent = Agent(
            agent_id="test.agent",
            name="Test Agent",
            role="test",
            department_id=dept.id
        )
        session.add(agent)
        session.commit()
        
        log = LearningLog(
            agent_id=agent.agent_id,
            feedback="Good performance",
            improvement="Improve code quality",
            score=0.85
        )
        session.add(log)
        session.commit()
        
        assert log.id is not None
        assert log.score == 0.85


class TestMessage:
    def test_create_message(self, session):
        message = Message(
            sender_id="ceo",
            recipient_id="cto",
            message_type="directive",
            content="Build the AI company",
            priority="high"
        )
        session.add(message)
        session.commit()
        
        assert message.id is not None
        assert message.message_type == "directive"
        assert message.priority == "high"


class TestDirective:
    def test_create_directive(self, session):
        directive = DirectiveRecord(
            content="Build 50 AI agents",
            source="board"
        )
        session.add(directive)
        session.commit()

        assert directive.id is not None
        assert directive.content == "Build 50 AI agents"
        assert directive.status == "pending"


# ── New schema tests ────────────────────────────────────────────────────────

from sqlalchemy import inspect as sa_inspect
from db.schema import (
    WorkflowRun, TaskRun, WorkflowSignal,
)


def _make_engine():
    engine = get_engine(":memory:")
    init_db(engine)
    return engine


def test_workflow_runs_table_exists():
    engine = _make_engine()
    assert "workflow_runs" in sa_inspect(engine).get_table_names()


def test_task_runs_table_exists():
    engine = _make_engine()
    assert "task_runs" in sa_inspect(engine).get_table_names()


def test_workflow_signals_table_exists():
    engine = _make_engine()
    assert "workflow_signals" in sa_inspect(engine).get_table_names()


def test_engine_pragmas_are_set():
    from sqlalchemy import text
    engine = get_engine(":memory:")
    with engine.connect() as conn:
        busy = conn.execute(text("PRAGMA busy_timeout")).scalar()
        assert busy == 5000


def test_agent_current_task_id_fk_points_to_task_runs():
    from sqlalchemy import inspect
    engine = _make_engine()
    inspector = inspect(engine)
    fks = inspector.get_foreign_keys("agents")
    task_fk = next(
        (f for f in fks if "current_task_id" in f["constrained_columns"]),
        None,
    )
    assert task_fk is not None
    assert task_fk["referred_table"] == "task_runs"


def test_writes_via_asyncio_gather_no_error():
    # DB writes are synchronous inside each coroutine so they serialise naturally;
    # this guards against import/session errors when called from async context.
    import asyncio
    from sqlalchemy.orm import sessionmaker
    from db.schema import db_session, AgentEvent

    engine = get_engine(":memory:")
    init_db(engine)
    sf = sessionmaker(bind=engine)

    async def write_event(i):
        with db_session(sf) as s:
            s.add(AgentEvent(agent_id=f"agent_{i}", event_type="test", message="x"))

    async def run():
        await asyncio.gather(*[write_event(i) for i in range(3)])

    asyncio.run(run())  # must not raise OperationalError