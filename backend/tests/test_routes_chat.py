import pytest

from app.api import routes_chat
from app.auth.jwt_validator import get_current_user


@pytest.fixture(autouse=True)
def _override_auth(app):
    app.dependency_overrides[get_current_user] = lambda: {"sub": "test-user"}
    yield
    app.dependency_overrides.pop(get_current_user, None)


def test_chat_rejects_empty_message(client):
    resp = client.post("/chat", json={"session_id": "s1", "message": "   "})
    assert resp.status_code == 400


def test_chat_happy_path_returns_reply_and_session_state(client, monkeypatch):
    monkeypatch.setattr(
        routes_chat,
        "run_agent_turn",
        lambda session_id, message: {
            "reply": "Here are some options.",
            "properties": [],
            "rental_listings": [],
            "map_data": None,
            "session_state": {"session_id": session_id, "budget": None},
        },
    )

    resp = client.post("/chat", json={"session_id": "s1", "message": "hi"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["session_id"] == "s1"
    assert body["reply"] == "Here are some options."
    assert body["properties"] == []
    assert body["map_data"] is None


def test_chat_maps_property_and_rental_listing_fields_correctly(client, monkeypatch):
    monkeypatch.setattr(
        routes_chat,
        "run_agent_turn",
        lambda session_id, message: {
            "reply": "Found some.",
            "properties": [
                {
                    "id": "p1",
                    "title": "Nice place",
                    "price": 200000,
                    "bhk": "2BHK",
                    "sqft": 900,
                    "locality": "Kondapur",
                    "city": "Hyderabad",
                    "pros": ["a"],
                    "cons": ["b"],
                }
            ],
            "rental_listings": [
                {
                    "title": "Rental A",
                    "url": "http://example.com",
                    "price": 25000,
                    "bhk": "2BHK",
                    "sqft": 850,
                    "location_text": "Kondapur, Hyderabad",
                    "lat": 17.4,
                    "lon": 78.3,
                    "source": "99acres",
                    "geocode_approximate": False,
                }
            ],
            "map_data": {
                "center": {"lat": 17.4, "lon": 78.3, "label": "Kondapur"},
                "amenities": [{"name": "Gym", "kinds": "sport", "distance_m": 200}],
            },
            "session_state": {"session_id": session_id},
        },
    )

    resp = client.post("/chat", json={"session_id": "s1", "message": "2bhk in kondapur"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["properties"][0]["id"] == "p1"
    assert body["rental_listings"][0]["source"] == "99acres"
    assert body["map_data"]["center"]["label"] == "Kondapur"
    assert body["map_data"]["amenities"][0]["name"] == "Gym"


def test_chat_skips_malformed_property_entries_instead_of_500ing(client, monkeypatch):
    monkeypatch.setattr(
        routes_chat,
        "run_agent_turn",
        lambda session_id, message: {
            "reply": "ok",
            "properties": [{"id": "bad", "price": "not-a-number"}],  # will fail int() coercion
            "rental_listings": [],
            "map_data": None,
            "session_state": {"session_id": session_id},
        },
    )

    resp = client.post("/chat", json={"session_id": "s1", "message": "hi"})

    assert resp.status_code == 200
    assert resp.json()["properties"] == []


def test_chat_returns_friendly_500_and_never_leaks_raw_exception_text(client, monkeypatch, caplog):
    def _boom(session_id, message):
        raise RuntimeError("some internal secret stack detail")

    monkeypatch.setattr(routes_chat, "run_agent_turn", _boom)

    resp = client.post("/chat", json={"session_id": "s1", "message": "hi"})

    assert resp.status_code == 500
    detail = resp.json()["detail"]
    assert "some internal secret stack detail" not in detail
    assert "RuntimeError" not in detail
