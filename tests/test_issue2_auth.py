import pytest
from fastapi.testclient import TestClient


VALID_KEY = "a" * 32   # 32-char key — meets minimum


@pytest.fixture
def app_with_auth(tmp_path, monkeypatch):
    db = str(tmp_path / "auth_test.db")
    monkeypatch.setenv("API_SECRET_KEY", VALID_KEY)
    import importlib
    import config.settings as cs
    importlib.reload(cs)
    from config.settings import settings
    settings.api_secret_key = VALID_KEY

    from api.main import create_app
    app = create_app(db_path=db)
    yield TestClient(app, raise_server_exceptions=False)

    # Teardown: restore the global singleton so other tests are not affected
    settings.api_secret_key = ""


def test_missing_key_returns_403(app_with_auth):
    r = app_with_auth.get("/workflows")
    assert r.status_code == 403
    assert r.json()["detail"] == "Invalid API key"


def test_wrong_key_returns_403(app_with_auth):
    r = app_with_auth.get("/workflows", headers={"X-API-Key": "wrong" * 8})
    assert r.status_code == 403


def test_valid_key_returns_200(app_with_auth):
    r = app_with_auth.get("/workflows", headers={"X-API-Key": VALID_KEY})
    assert r.status_code == 200


def test_health_requires_no_key(app_with_auth):
    r = app_with_auth.get("/health")
    assert r.status_code == 200   # health is always exempt


def test_short_key_raises_on_settings_load():
    from pydantic import ValidationError
    from config.settings import Settings
    with pytest.raises((ValidationError, ValueError)):
        Settings(api_secret_key="tooshort")


def test_sse_no_key_returns_403(app_with_auth):
    r = app_with_auth.get("/stream/logs")
    assert r.status_code == 403


def test_sse_valid_query_param_accepted(app_with_auth):
    r = app_with_auth.get(f"/stream/logs?api_key={VALID_KEY}")
    assert r.status_code == 200


def test_sse_valid_header_beats_no_query_param(app_with_auth):
    r = app_with_auth.get("/stream/logs", headers={"X-API-Key": VALID_KEY})
    assert r.status_code == 200
