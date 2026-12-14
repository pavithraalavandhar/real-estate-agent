import logging

from fastapi import APIRouter, Depends, HTTPException

from app.schemas.models import (
    ChatRequest,
    ChatResponse,
    PropertyCard,
    RentalListing,
    Amenity,
    MapData,
    MapCenter,
)
from app.agent.agent_factory import run_agent_turn
from app.auth.jwt_validator import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest, _user: dict = Depends(get_current_user)):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="message cannot be empty")

    try:
        result = run_agent_turn(req.session_id, req.message)
    except Exception as exc:
        # run_agent_turn already catches agent/tool-level failures internally and
        # returns a friendly reply for those. Reaching here means something broke
        # outside that (e.g. session storage). Log the real error for debugging,
        # but never surface raw exception text to the user.
        logger.exception("Unhandled error in /chat for session %s", req.session_id)
        raise HTTPException(
            status_code=500,
            detail="Something went wrong on my end. Please try sending that again.",
        ) from exc

    properties = []
    for p in result.get("properties", []):
        try:
            properties.append(
                PropertyCard(
                    id=str(p.get("id", "")),
                    title=p.get("title", "Property"),
                    price=int(p.get("price", 0)),
                    bhk=str(p.get("bhk", "-")),
                    sqft=int(p.get("sqft", 0)),
                    locality=p.get("locality", ""),
                    city=p.get("city", ""),
                    pros=p.get("pros", []),
                    cons=p.get("cons", []),
                )
            )
        except Exception:
            continue

    rental_listings = []
    for r in result.get("rental_listings", []):
        try:
            rental_listings.append(
                RentalListing(
                    title=r.get("title", "Rental listing"),
                    url=r.get("url", ""),
                    price=r.get("price"),
                    bhk=r.get("bhk", "Unknown"),
                    sqft=r.get("sqft"),
                    location_text=r.get("location_text", ""),
                    lat=r.get("lat"),
                    lon=r.get("lon"),
                    source=r.get("source", "unknown"),
                    geocode_approximate=bool(r.get("geocode_approximate", False)),
                )
            )
        except Exception:
            continue

    map_data = None
    raw_map = result.get("map_data")
    if raw_map:
        center = None
        if raw_map.get("center"):
            center = MapCenter(**raw_map["center"])
        amenities = []
        for a in raw_map.get("amenities", []):
            try:
                amenities.append(Amenity(**a))
            except Exception:
                continue
        map_data = MapData(
            center=center,
            rental_listings=rental_listings,
            amenities=amenities,
        )

    return ChatResponse(
        session_id=req.session_id,
        reply=result["reply"],
        properties=properties,
        rental_listings=rental_listings,
        map_data=map_data,
        session_state=result["session_state"],
    )
