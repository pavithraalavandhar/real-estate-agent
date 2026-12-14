import pytest

from app.tools import tavily_client
from app.tools.tavily_client import TavilyNotConfigured, search


class _FakeResponse:
    def __init__(self, json_data=None, status_code=200, text=""):
        self._json = json_data if json_data is not None else {"results": []}
        self.status_code = status_code
        self.text = text

    def json(self):
        return self._json


def test_raises_not_configured_when_no_key(monkeypatch):
    monkeypatch.setattr(tavily_client.settings, "tavily_api_key", "")

    with pytest.raises(TavilyNotConfigured):
        search("2BHK flats for rent in Kondapur, Hyderabad")


def test_returns_results_list_on_success(monkeypatch):
    monkeypatch.setattr(tavily_client.settings, "tavily_api_key", "fake-key")
    captured = {}

    def _fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["timeout"] = timeout
        return _FakeResponse(json_data={"results": [{"title": "Flat A"}, {"title": "Flat B"}]})

    monkeypatch.setattr(tavily_client.requests, "post", _fake_post)

    rows = search("2BHK flats for rent in Kondapur, Hyderabad", timeout=15)

    assert rows == [{"title": "Flat A"}, {"title": "Flat B"}]
    assert captured["timeout"] == 15
    assert captured["json"]["query"] == "2BHK flats for rent in Kondapur, Hyderabad"
    assert captured["headers"]["Authorization"] == "Bearer fake-key"


def test_include_domains_is_passed_through_when_given(monkeypatch):
    monkeypatch.setattr(tavily_client.settings, "tavily_api_key", "fake-key")
    captured = {}

    def _fake_post(url, headers=None, json=None, timeout=None):
        captured["json"] = json
        return _FakeResponse()

    monkeypatch.setattr(tavily_client.requests, "post", _fake_post)

    search("query", include_domains=["99acres.com"])

    assert captured["json"]["include_domains"] == ["99acres.com"]


def test_include_domains_omitted_when_not_given(monkeypatch):
    monkeypatch.setattr(tavily_client.settings, "tavily_api_key", "fake-key")
    captured = {}

    def _fake_post(url, headers=None, json=None, timeout=None):
        captured["json"] = json
        return _FakeResponse()

    monkeypatch.setattr(tavily_client.requests, "post", _fake_post)

    search("query")

    assert "include_domains" not in captured["json"]


def test_raises_value_error_on_non_2xx_status(monkeypatch):
    monkeypatch.setattr(tavily_client.settings, "tavily_api_key", "fake-key")
    monkeypatch.setattr(
        tavily_client.requests,
        "post",
        lambda *a, **k: _FakeResponse(status_code=429, text="rate limited"),
    )

    with pytest.raises(ValueError, match="429"):
        search("query")


def test_default_timeout_constant_is_reasonably_small():
    # Guards against re-introducing a very long default timeout.
    assert tavily_client.DEFAULT_TIMEOUT <= 30
