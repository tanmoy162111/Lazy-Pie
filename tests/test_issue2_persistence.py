import pytest
from datetime import datetime, UTC
from sqlalchemy.orm import sessionmaker
from db.schema import Base, Agent, AgentEvent, Department, AgentStatus, init_db, db_session
from agents.base import BaseAgent, Task, Priority, AgentState


@pytest.fixture
def engine():
    e = init_db(db_path=":memory:")
    return e


@pytest.fixture
def session_factory(engine):
    return sessionmaker(bind=engine, expire_on_commit=False)


@pytest.fixture
def seeded_agent(session_factory):
    """Insert an Agent row and return an in-memory BaseAgent wired to the DB."""
    with db_session(session_factory) as session:
        dept = Department(name="Engineering")
        session.add(dept)
        session.flush()
        row = Agent(
            agent_id="eng.lead",
            name="Eng Lead",
            role="lead",
            department_id=dept.id,
        )
        session.add(row)
    agent = _ConcreteAgent(
        agent_id="eng.lead",
        name="Eng Lead",
        role="lead",
        session_factory=session_factory,
    )
    return agent, session_factory


class _ConcreteAgent(BaseAgent):
    async def _execute(self, task: Task):
        return f"done: {task.title}"


class TestPersistState:
    async def test_status_busy_on_task_start(self, seeded_agent):
        agent, sf = seeded_agent
        task = Task(id=1, title="Test", description="desc", priority=Priority.NORMAL)

        captured = []
        original = agent._persist_state
        async def spy(state):
            captured.append(state)
            await original(state)
        agent._persist_state = spy

        await agent.execute_task(task)

        assert AgentState.BUSY in captured
        assert AgentState.IDLE in captured

    async def test_db_row_updated_to_busy(self, seeded_agent):
        agent, sf = seeded_agent
        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        await agent.execute_task(task)
        with db_session(sf) as session:
            row = session.query(Agent).filter_by(agent_id="eng.lead").one()
        assert row.status == AgentStatus.IDLE
        assert row.last_active_at is not None

    async def test_event_inserted_on_state_change(self, seeded_agent):
        agent, sf = seeded_agent
        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        await agent.execute_task(task)
        with db_session(sf) as session:
            events = session.query(AgentEvent).filter_by(agent_id="eng.lead").all()
        assert len(events) >= 2  # at least BUSY and IDLE transitions
        event_types = {e.event_type for e in events}
        assert "state_change" in event_types

    async def test_error_state_persisted_on_exception(self, seeded_agent):
        agent, sf = seeded_agent

        async def fail(task):
            raise ValueError("boom")
        agent._execute = fail

        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        await agent.execute_task(task)
        with db_session(sf) as session:
            row = session.query(Agent).filter_by(agent_id="eng.lead").one()
        assert row.status == AgentStatus.ERROR

    async def test_no_db_call_when_no_session_factory(self):
        agent = _ConcreteAgent(agent_id="x", name="X", role="r")
        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        # Must not raise even without session_factory
        result = await agent.execute_task(task)
        assert result.success is True
