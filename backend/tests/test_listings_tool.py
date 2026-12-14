import pytest

from app.tools import listings_tool


SAMPLE = [
    {
        "id": "l1",
        "title": "Cozy 2BHK",
        "price": 200000,
        "bhk": "2BHK",
        "bhk_num": 2,
        "sqft": 900,
        "locality": "Round Rock",
        "city": "Austin",
        "pros": ["quiet"],
        "cons": ["far"],
    },
    {
        "id": "l2",
        "title": "Spacious 4BHK",
        "price": 500000,
        "bhk": "4BHK",
        "bhk_num": 4,
        "sqft": 2500,
        "locality": "Downtown",
        "city": "Austin",
        "pros": ["central"],
        "cons": ["pricey"],
    },
    {
        "id": "l3",
        "title": "NYC Studio",
        "price": 350000,
        "bhk": "1BHK",
        "bhk_num": 1,
        "sqft": 500,
        "locality": "Brooklyn",
        "city": "New York",
        "pros": [],
        "cons": [],
    },
]


@pytest.fixture(autouse=True)
def _fixed_dataset(monkeypatch):
    monkeypatch.setattr(listings_tool, "_load_listings", lambda: SAMPLE)


def test_no_filters_returns_everything():
    result = listings_tool.search_listings.invoke({})
    assert result["count"] == 3
    assert len(result["listings"]) == 3


def test_filter_by_city_is_case_insensitive_substring():
    result = listings_tool.search_listings.invoke({"city": "austin"})
    assert result["count"] == 2
    assert all(l["city"] == "Austin" for l in result["listings"])


def test_filter_by_max_budget():
    result = listings_tool.search_listings.invoke({"max_budget": 250000})
    assert result["count"] == 1
    assert result["listings"][0]["id"] == "l1"


def test_filter_by_min_bhk():
    result = listings_tool.search_listings.invoke({"min_bhk": 3})
    assert result["count"] == 1
    assert result["listings"][0]["id"] == "l2"


def test_filter_by_locality_substring():
    result = listings_tool.search_listings.invoke({"locality": "brook"})
    assert result["count"] == 1
    assert result["listings"][0]["id"] == "l3"


def test_combined_filters_are_all_applied_together():
    result = listings_tool.search_listings.invoke(
        {"city": "Austin", "max_budget": 600000, "min_bhk": 4}
    )
    assert result["count"] == 1
    assert result["listings"][0]["id"] == "l2"


def test_no_matches_returns_empty_list_not_an_error():
    result = listings_tool.search_listings.invoke({"city": "Nowhere"})
    assert result["count"] == 0
    assert result["listings"] == []


def test_bhk_num_internal_field_is_stripped_from_results():
    result = listings_tool.search_listings.invoke({})
    for listing in result["listings"]:
        assert "bhk_num" not in listing
