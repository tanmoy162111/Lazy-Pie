import pytest
from sqlalchemy.orm import sessionmaker

from api.main import create_app
from db.schema import AgentEvent, db_session


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
def session_factory(app):
    return sessionmaker(bind=app.state.engine)


class TestLastEventIdFiltering:
    def test_filter_by_last_event_id(self, session_factory):
        from db.schema import AgentEvent, db_session
        with db_session(session_factory) as session:
            for i in range(5):
                session.add(AgentEvent(agent_id="ceo", event_type="tick", message=f"e{i}"))
        with db_session(session_factory) as session:
            all_events = session.query(AgentEvent).order_by(AgentEvent.id).all()
            ids = [e.id for e in all_events]
        cutoff_id = ids[2]
        with db_session(session_factory) as session:
            new_events = session.query(AgentEvent).filter(
                AgentEvent.id > cutoff_id
            ).order_by(AgentEvent.id).all()
            new_ids = [e.id for e in new_events]
        assert len(new_ids) == 2
        assert all(eid > cutoff_id for eid in new_ids)

    def test_no_events_after_last_id_returns_empty(self, session_factory):
        with db_session(session_factory) as session:
            session.add(AgentEvent(agent_id="ceo", event_type="tick", message="e1"))
        with db_session(session_factory) as session:
            last = session.query(AgentEvent).order_by(AgentEvent.id.desc()).first()
            last_id = last.id
        with db_session(session_factory) as session:
            new_events = session.query(AgentEvent).filter(
                AgentEvent.id > last_id
            ).all()
        assert new_events == []
