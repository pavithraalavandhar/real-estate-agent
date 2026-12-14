import requests

from app.tools import nominatim_tool


class _FakeResponse:
    def __init__(self, json_data, status_code=200):
        self._json = json_data
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self):
        return self._json


def test_geocode_raw_returns_lat_lon_and_candidates(monkeypatch):
    fake_results = [
        {
            "lat": "17.4615",
            "lon": "78.3667",
            "display_name": "Kondapur, Hyderabad, Telangana, India",
            "address": {"suburb": "Kondapur", "city": "Hyderabad"},
        },
        {
            "lat": "17.44",
            "lon": "78.38",
            "display_name": "Gachibowli, Hyderabad, Telangana, India",
            "address": {"suburb": "Gachibowli"},
        },
    ]
    monkeypatch.setattr(
        nominatim_tool.requests, "get", lambda *a, **k: _FakeResponse(fake_results)
    )

    result = nominatim_tool._geocode_raw("Kondapur, Hyderabad")

    assert result["lat"] == 17.4615
    assert result["lon"] == 78.3667
    assert result["display_name"] == "Kondapur, Hyderabad, Telangana, India"
    assert "Kondapur" in result["candidate_localities"]
    assert "Gachibowli" in result["candidate_localities"]


def test_geocode_raw_no_results_returns_error_dict(monkeypatch):
    monkeypatch.setattr(nominatim_tool.requests, "get", lambda *a, **k: _FakeResponse([]))

    result = nominatim_tool._geocode_raw("Nowhere Land")

    assert "error" in result
    assert "Nowhere Land" in result["error"]


def test_geocode_raw_handles_request_exception_gracefully(monkeypatch):
    def _raise(*a, **k):
        raise requests.ConnectionError("network down")

    monkeypatch.setattr(nominatim_tool.requests, "get", _raise)

    result = nominatim_tool._geocode_raw("Kondapur")

    assert "error" in result
    assert "Nominatim request failed" in result["error"]


def test_geocode_raw_handles_http_error_status(monkeypatch):
    monkeypatch.setattr(
        nominatim_tool.requests, "get", lambda *a, **k: _FakeResponse({}, status_code=500)
    )

    result = nominatim_tool._geocode_raw("Kondapur")

    assert "error" in result


def test_geocode_location_tool_delegates_to_geocode_raw(monkeypatch):
    monkeypatch.setattr(
        nominatim_tool,
        "_geocode_raw",
        lambda location: {"lat": 1.0, "lon": 2.0, "display_name": location, "candidate_localities": []},
    )

    result = nominatim_tool.geocode_location.invoke({"location": "Austin, TX"})

    assert result == {"lat": 1.0, "lon": 2.0, "display_name": "Austin, TX", "candidate_localities": []}
