import pytest
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text, inspect
from db.schema import (
    Base, Agent, AgentEvent, AgentStatus, Department,
    get_engine, init_db, prune_agent_events, db_session
)


@pytest.fixture
def engine():
    e = get_engine(":memory:")
    init_db(engine=e)
    return e


@pytest.fixture
def session_factory(engine):
    Session = sessionmaker(bind=engine)
    return Session


class TestAgentEventModel:
    def test_agent_event_table_exists(self, engine):
        inspector = inspect(engine)
        assert "agent_events" in inspector.get_table_names()

    def test_agent_event_columns(self, engine):
        inspector = inspect(engine)
        cols = {c["name"] for c in inspector.get_columns("agent_events")}
        assert {"id", "agent_id", "event_type", "message", "metadata", "timestamp"} <= cols

    def test_create_agent_event(self, session_factory):
        with db_session(session_factory) as session:
            event = AgentEvent(
                agent_id="ceo",
                event_type="state_change",
                message="idle -> busy",
                event_metadata={"task_id": 1},
            )
            session.add(event)
            session.flush()
            assert event.id is not None
            assert event.event_type == "state_change"


class TestAgentNewColumns:
    def test_agent_has_current_task_id_column(self, engine):
        inspector = inspect(engine)
        cols = {c["name"] for c in inspector.get_columns("agents")}
        assert "current_task_id" in cols
        assert "last_active_at" in cols

    def test_agent_new_columns_nullable(self, session_factory):
        with db_session(session_factory) as session:
            dept = Department(name="Engineering")
            session.add(dept)
            session.flush()
            agent = Agent(
                agent_id="eng.lead",
                name="Eng Lead",
                role="lead",
                department_id=dept.id,
            )
            session.add(agent)
            session.flush()
            assert agent.current_task_id is None
            assert agent.last_active_at is None


class TestWALMode:
    def test_wal_pragma_applied(self, tmp_path):
        import os
        db_file = str(tmp_path / "test_wal.db")
        e = get_engine(db_file)
        init_db(engine=e)
        with e.connect() as conn:
            result = conn.execute(text("PRAGMA journal_mode")).fetchone()
        e.dispose()
        assert result[0] == "wal"


class TestPruneAgentEvents:
    def test_prune_keeps_newest_n_rows(self, session_factory):
        with db_session(session_factory) as session:
            for i in range(15):
                session.add(AgentEvent(
                    agent_id="ceo",
                    event_type="tick",
                    message=f"event {i}",
                ))
        prune_agent_events(session_factory, max_rows=10)
        with db_session(session_factory) as session:
            count = session.query(AgentEvent).count()
        assert count == 10

    def test_prune_keeps_rows_when_under_limit(self, session_factory):
        with db_session(session_factory) as session:
            for i in range(5):
                session.add(AgentEvent(agent_id="ceo", event_type="tick", message=f"e{i}"))
        prune_agent_events(session_factory, max_rows=10)
        with db_session(session_factory) as session:
            count = session.query(AgentEvent).count()
        assert count == 5
