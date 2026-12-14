"""
Covers the timeout-mismatch bug: the frontend's axios request timeout must
have headroom above the backend's worst-case rental-lookup latency, and a
single slow/failing site must not block the whole search_rental_listings
call for anywhere near as long as it used to (90s).
"""
from app.tools import india_rental_tool


def test_request_timeout_is_well_under_frontend_timeout():
    # frontend-react/src/api/client.js sets axios timeout to 90000ms (90s).
    # The per-site Tavily timeout must leave real headroom under that, since
    # the agent also needs time for its own LLM round trips on top of the
    # tool call itself.
    frontend_timeout_seconds = 90
    assert india_rental_tool.REQUEST_TIMEOUT < frontend_timeout_seconds
    assert india_rental_tool.REQUEST_TIMEOUT <= 30


def test_run_one_site_falls_back_cleanly_when_no_api_key_configured(monkeypatch):
    monkeypatch.setattr(india_rental_tool.settings, "tavily_api_key", "")
    site = india_rental_tool.SITES[0]
    assert site["key"] == "99acres"

    result = india_rental_tool._run_one_site(
        site, city="Hyderabad", locality="Kondapur", max_budget=25000, min_bhk=2, max_results=8
    )

    assert result["listings"] == []
    assert result["error"] == "TAVILY_API_KEY is not set"


def test_run_one_site_catches_slow_or_failing_search_without_hanging(monkeypatch):
    def _raise_timeout(query, include_domains=None, max_results=10, search_depth="basic", timeout=None):
        raise TimeoutError("simulated slow Tavily search")

    monkeypatch.setattr(india_rental_tool.settings, "tavily_api_key", "fake-key")
    monkeypatch.setattr(india_rental_tool, "search", _raise_timeout)

    site = india_rental_tool.SITES[0]
    result = india_rental_tool._run_one_site(
        site, city="Hyderabad", locality="Kondapur", max_budget=25000, min_bhk=2, max_results=8
    )

    assert result["listings"] == []
    assert "TimeoutError" in result["error"]


def test_merge_round_robin_prevents_one_site_from_starving_others():
    per_site_results = [
        {"site": "99acres", "listings": [{"title": "A1"}], "error": None},
        {"site": "magicbricks", "listings": [{"title": f"M{i}"} for i in range(10)], "error": None},
        {"site": "nobroker", "listings": [{"title": "N1"}, {"title": "N2"}], "error": None},
        {"site": "housing", "listings": [], "error": "no results indexed"},
    ]

    merged = india_rental_tool._merge_round_robin(per_site_results)

    # A single well-indexed site (magicbricks) must not push the sparse
    # sites' listings entirely out of the first `max_results` slice.
    top_4_titles = {item["title"] for item in merged[:4]}
    assert "A1" in top_4_titles
    assert "N1" in top_4_titles


def test_enrich_missing_coordinates_jitters_listings_sharing_a_locality(monkeypatch):
    # Simulates the real-world case: multiple listings share the exact same
    # locality-level location_text (Tavily gives us no per-listing address),
    # so without jitter they'd all geocode to one identical point and stack
    # invisibly on top of each other on the map.
    monkeypatch.setattr(
        india_rental_tool, "_geocode_raw", lambda query: {"lat": 13.07, "lon": 80.21}
    )
    listings = [
        {"title": "Listing A", "url": "https://a.example/1", "location_text": "Arumbakkam, Chennai", "lat": None, "lon": None},
        {"title": "Listing B", "url": "https://b.example/2", "location_text": "Arumbakkam, Chennai", "lat": None, "lon": None},
        {"title": "Listing C", "url": "https://c.example/3", "location_text": "Arumbakkam, Chennai", "lat": None, "lon": None},
    ]

    india_rental_tool._enrich_missing_coordinates(listings, fallback_area="Arumbakkam, Chennai")

    coords = {(l["lat"], l["lon"]) for l in listings}
    assert len(coords) == 3, "listings sharing a locality must not collide on the exact same pin"
    # First occurrence keeps the un-jittered geocoded point.
    assert listings[0]["lat"] == 13.07 and listings[0]["lon"] == 80.21


def test_search_rental_listings_falls_back_to_mock_when_all_sites_fail(monkeypatch):
    monkeypatch.setattr(india_rental_tool.settings, "tavily_api_key", "")

    result = india_rental_tool.search_rental_listings.invoke(
        {"city": "Hyderabad", "locality": "Kondapur", "max_budget": 25000, "min_bhk": 2, "max_results": 5}
    )

    assert "listings" in result
    assert "mock_fallback" in result["sources"]
