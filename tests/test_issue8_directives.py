import pytest
from httpx import ASGITransport, AsyncClient

from api.main import create_app


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


class TestCreateDirective:
    async def test_create_directive_returns_201(self, client):
        resp = await client.post("/directives", json={
            "content": "Build a landing page",
            "thread_id": "abc-123",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "pending"
        assert "id" in data

    async def test_directive_persisted_in_db(self, client, app):
        resp = await client.post("/directives", json={
            "content": "Hire engineers",
            "thread_id": "t1",
        })
        directive_id = resp.json()["id"]
        from sqlalchemy.orm import sessionmaker

        from db.schema import DirectiveRecord, db_session
        sf = sessionmaker(bind=app.state.engine)
        with db_session(sf) as session:
            row = session.query(DirectiveRecord).filter_by(id=directive_id).one()
            assert row.content == "Hire engineers"
            assert row.status == "pending"


class TestApproveDirective:
    async def test_approve_directive(self, client):
        create_resp = await client.post("/directives", json={
            "content": "Deploy to production",
            "thread_id": "t2",
        })
        did = create_resp.json()["id"]
        resp = await client.post(f"/directives/{did}/approve", json={"approved": True})
        assert resp.status_code == 200
        assert resp.json()["status"] == "approved"

    async def test_reject_directive(self, client):
        create_resp = await client.post("/directives", json={
            "content": "Deploy to production",
            "thread_id": "t3",
        })
        did = create_resp.json()["id"]
        resp = await client.post(f"/directives/{did}/approve", json={"approved": False})
        assert resp.status_code == 200
        assert resp.json()["status"] == "cancelled"

    async def test_approve_nonexistent_returns_404(self, client):
        resp = await client.post("/directives/9999/approve", json={"approved": True})
        assert resp.status_code == 404
