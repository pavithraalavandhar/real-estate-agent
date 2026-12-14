import requests

from app.tools import opentripmap_tool


class _FakeResponse:
    def __init__(self, json_data, status_code=200):
        self._json = json_data
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self):
        return self._json


def test_returns_error_when_api_key_not_configured(monkeypatch):
    monkeypatch.setattr(opentripmap_tool.settings, "opentripmap_api_key", "")

    result = opentripmap_tool.find_nearby_places.invoke({"lat": 17.4, "lon": 78.4})

    assert result["places"] == []
    assert "OPENTRIPMAP_API_KEY" in result["error"]


def test_returns_sorted_places_when_configured(monkeypatch):
    monkeypatch.setattr(opentripmap_tool.settings, "opentripmap_api_key", "fake-key")
    fake_places = [
        {"name": "Far Park", "kinds": "leisure", "dist": 1500.0, "point": {"lat": 17.5, "lon": 78.5}},
        {"name": "Near Gym", "kinds": "sport", "dist": 200.0, "point": {"lat": 17.41, "lon": 78.41}},
        {"name": "", "kinds": "shops", "dist": 50.0, "point": {"lat": 17.4, "lon": 78.4}},  # no name -> skipped
    ]
    monkeypatch.setattr(
        opentripmap_tool.requests, "get", lambda *a, **k: _FakeResponse(fake_places)
    )

    result = opentripmap_tool.find_nearby_places.invoke({"lat": 17.4, "lon": 78.4})

    assert result["count"] == 2
    names = [p["name"] for p in result["places"]]
    assert names == ["Near Gym", "Far Park"]  # sorted by distance ascending
    assert result["places"][0]["distance_m"] == 200


def test_handles_request_exception_gracefully(monkeypatch):
    monkeypatch.setattr(opentripmap_tool.settings, "opentripmap_api_key", "fake-key")

    def _raise(*a, **k):
        raise requests.Timeout("slow")

    monkeypatch.setattr(opentripmap_tool.requests, "get", _raise)

    result = opentripmap_tool.find_nearby_places.invoke({"lat": 17.4, "lon": 78.4})

    assert result["places"] == []
    assert "OpenTripMap request failed" in result["error"]


def test_handles_http_error_status(monkeypatch):
    monkeypatch.setattr(opentripmap_tool.settings, "opentripmap_api_key", "fake-key")
    monkeypatch.setattr(
        opentripmap_tool.requests, "get", lambda *a, **k: _FakeResponse({}, status_code=503)
    )

    result = opentripmap_tool.find_nearby_places.invoke({"lat": 17.4, "lon": 78.4})

    assert result["places"] == []
    assert "error" in result
