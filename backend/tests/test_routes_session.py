import pytest

from app.agent.memory import session_memory
from app.auth.jwt_validator import get_current_user


@pytest.fixture(autouse=True)
def _override_auth(app):
    app.dependency_overrides[get_current_user] = lambda: {"sub": "test-user"}
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(autouse=True)
def _clean_session():
    session_memory.delete("session-endpoint-test")
    yield
    session_memory.delete("session-endpoint-test")


def test_get_session_creates_default_state_if_new(client):
    resp = client.get("/session/session-endpoint-test")
    assert resp.status_code == 200
    body = resp.json()
    assert body["session_id"] == "session-endpoint-test"
    assert body["budget"] is None


def test_get_session_reflects_prior_updates(client):
    session_memory.update("session-endpoint-test", budget=15000)

    resp = client.get("/session/session-endpoint-test")

    assert resp.json()["budget"] == 15000


def test_delete_session_resets_state(client):
    session_memory.update("session-endpoint-test", budget=15000)

    resp = client.delete("/session/session-endpoint-test")

    assert resp.status_code == 200
    assert resp.json() == {"status": "reset", "session_id": "session-endpoint-test"}
    assert session_memory.get("session-endpoint-test")["budget"] is None
