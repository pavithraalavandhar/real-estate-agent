import pytest
from pydantic import ValidationError

from app.schemas.models import (
    ChatRequest,
    PropertyCard,
    RentalListing,
    Amenity,
    MapCenter,
    MapData,
    ChatResponse,
    SessionState,
)


def test_chat_request_requires_session_id_and_message():
    with pytest.raises(ValidationError):
        ChatRequest(session_id="s1")


def test_property_card_defaults_pros_cons_to_empty_lists():
    card = PropertyCard(id="p1", title="Home", price=100, bhk="2BHK", sqft=900, locality="X", city="Y")
    assert card.pros == []
    assert card.cons == []


def test_rental_listing_has_sensible_defaults():
    listing = RentalListing(title="A rental")
    assert listing.url == ""
    assert listing.price is None
    assert listing.bhk == "Unknown"
    assert listing.source == "unknown"
    assert listing.geocode_approximate is False


def test_amenity_optional_fields_default_to_none():
    amenity = Amenity(name="Gym")
    assert amenity.kinds is None
    assert amenity.distance_m is None


def test_map_center_requires_lat_lon():
    with pytest.raises(ValidationError):
        MapCenter(label="somewhere")


def test_map_data_defaults_to_empty_collections():
    data = MapData()
    assert data.center is None
    assert data.rental_listings == []
    assert data.amenities == []


def test_chat_response_requires_session_id_and_reply():
    resp = ChatResponse(session_id="s1", reply="hello")
    assert resp.properties == []
    assert resp.rental_listings == []
    assert resp.map_data is None
    assert resp.session_state == {}


def test_session_state_defaults():
    state = SessionState(session_id="s1")
    assert state.budget is None
    assert state.preferred_localities == []
    assert state.must_have_amenities == []
