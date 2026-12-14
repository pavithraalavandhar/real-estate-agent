from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class ChatRequest(BaseModel):
    session_id: str
    message: str


class PropertyCard(BaseModel):
    id: str
    title: str
    price: int
    bhk: str
    sqft: int
    locality: str
    city: str
    pros: List[str] = []
    cons: List[str] = []


class RentalListing(BaseModel):
    title: str
    url: str = ""
    price: Optional[int] = None  # monthly rent, USD
    bhk: str = "Unknown"
    sqft: Optional[int] = None
    location_text: str = ""
    lat: Optional[float] = None
    lon: Optional[float] = None
    source: str = "unknown"  # "craigslist_rss" or "mock_fallback"
    geocode_approximate: bool = False


class Amenity(BaseModel):
    name: str
    kinds: Optional[str] = None
    distance_m: Optional[int] = None
    lat: Optional[float] = None
    lon: Optional[float] = None


class MapCenter(BaseModel):
    lat: float
    lon: float
    label: str = ""


class MapData(BaseModel):
    center: Optional[MapCenter] = None
    rental_listings: List[RentalListing] = []
    amenities: List[Amenity] = []


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    properties: List[PropertyCard] = []
    rental_listings: List[RentalListing] = []
    map_data: Optional[MapData] = None
    session_state: Dict[str, Any] = {}


class SessionState(BaseModel):
    session_id: str
    budget: Optional[int] = None
    preferred_localities: List[str] = []
    commute: Optional[Dict[str, Any]] = None
    family_size: Optional[int] = None
    must_have_amenities: List[str] = []
    liked_homes: List[str] = []
    rejected_homes: List[str] = []
