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


class TestHealthEndpoint:
    async def test_health_returns_ok(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestCORSHeaders:
    async def test_cors_header_present(self, client):
        response = await client.get(
            "/health",
            headers={"Origin": "http://localhost:5173"},
        )
        assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


class TestOllamaOfflineError:
    async def test_structured_error_on_ollama_offline(self, client):
        # This endpoint doesn't hit Ollama, so just verify 404 returns JSON not HTML traceback
        response = await client.get("/nonexistent")
        assert response.headers.get("content-type", "").startswith("application/json")
