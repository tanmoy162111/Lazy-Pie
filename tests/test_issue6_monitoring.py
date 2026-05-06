import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.orm import sessionmaker

from api.main import create_app
from db.schema import Agent, AgentStatus, Department, db_session


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
def seeded_app(app):
    sf = sessionmaker(bind=app.state.engine)
    with db_session(sf) as session:
        dept = Department(name="Engineering")
        session.add(dept)
        session.flush()
        mgr = Agent(
            agent_id="ceo",
            name="CEO",
            role="ceo",
            department_id=dept.id,
            status=AgentStatus.ACTIVE,
        )
        session.add(mgr)
        session.flush()
        sub = Agent(
            agent_id="cto",
            name="CTO",
            role="cto",
            department_id=dept.id,
            manager_id=mgr.id,
            status=AgentStatus.IDLE,
        )
        session.add(sub)
    return app


@pytest.fixture
async def seeded_client(seeded_app):
    async with AsyncClient(transport=ASGITransport(app=seeded_app), base_url="http://test") as c:
        yield c


class TestAgentsTree:
    async def test_tree_returns_ceo_at_root(self, seeded_client):
        resp = await seeded_client.get("/agents/tree")
        assert resp.status_code == 200
        data = resp.json()
        assert data["agent_id"] == "ceo"

    async def test_tree_includes_children(self, seeded_client):
        resp = await seeded_client.get("/agents/tree")
        data = resp.json()
        assert len(data.get("children", [])) >= 1
        child_ids = [c["agent_id"] for c in data["children"]]
        assert "cto" in child_ids

    async def test_tree_empty_db_returns_empty(self, client):
        resp = await client.get("/agents/tree")
        assert resp.status_code == 200
        data = resp.json()
        assert data is None or data == {}


class TestTasks:
    async def test_tasks_returns_list(self, seeded_client):
        resp = await seeded_client.get("/agents/tasks")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)


class TestCompanyStatus:
    async def test_company_status_fields(self, seeded_client):
        resp = await seeded_client.get("/agents/company/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_agents" in data
        assert "active_count" in data
        assert "directives_today" in data
        assert data["total_agents"] == 2
