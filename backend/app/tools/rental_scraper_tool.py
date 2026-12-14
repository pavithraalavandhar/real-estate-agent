"""
Rental listings web-scraper tool.

Nominatim/OpenTripMap only give us coordinates + nearby amenities — neither
tells us which houses are actually available *for rent*. This tool fills
that gap by pulling real rental postings from Craigslist's public search
RSS feed (a feed explicitly published for programmatic consumption, which
is far more stable than scraping rendered HTML) and normalizing them into
address/BHK/rent/lat/lon records the agent and map UI can use.

IMPORTANT — read before using in production:
- Craigslist's Terms of Use restrict automated/bulk scraping. This
  implementation is for educational/demo purposes: it makes a small number
  of requests per user query, respects a short timeout, and identifies
  itself with a descriptive User-Agent. For production use, switch to a
  licensed rental data provider/API (e.g. Apartments.com, Rentals.com,
  RentSpree, Zillow's partner API, or a local MLS/RETS feed) instead of
  scraping.
- Not every posting includes an exact street address or coordinates —
  landlords often show only a neighborhood/cross-street. Where Craigslist
  doesn't supply coordinates, we geocode the neighborhood/city text via
  Nominatim to get an approximate map position.
- If Craigslist is unreachable, blocks the request, or returns nothing
  parseable, this tool transparently falls back to the bundled mock rental
  dataset so the app keeps working end-to-end (clearly flagged via the
  `source` field on each listing).
"""
import re
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

import requests
from langchain_core.tools import tool

from app.tools.nominatim_tool import _geocode_raw
from app.tools.listings_tool import _load_listings

HEADERS = {"User-Agent": "real-estate-assistant-demo/1.0 (educational project)"}
REQUEST_TIMEOUT = 10

# Common US city -> Craigslist subdomain mapping. Extend as needed, or pass
# `craigslist_subdomain` directly if you know it (e.g. "sfbay", "newyork").
CITY_SUBDOMAIN_MAP = {
    "austin": "austin",
    "new york": "newyork",
    "new york city": "newyork",
    "nyc": "newyork",
    "san francisco": "sfbay",
    "los angeles": "losangeles",
    "chicago": "chicago",
    "seattle": "seattle",
    "boston": "boston",
    "houston": "houston",
    "dallas": "dallas",
    "atlanta": "atlanta",
    "denver": "denver",
    "miami": "miami",
    "portland": "portland",
    "phoenix": "phoenix",
    "san diego": "sandiego",
    "washington": "washingtondc",
    "washington dc": "washingtondc",
}

TITLE_PRICE_RE = re.compile(r"\$([\d,]+)")
TITLE_BR_RE = re.compile(r"(\d+)\s*br", re.IGNORECASE)
TITLE_SQFT_RE = re.compile(r"(\d+)\s*ft2", re.IGNORECASE)
TITLE_LOCATION_RE = re.compile(r"\(([^)]+)\)\s*$")

GEO_NS = {"georss": "http://www.georss.org/georss", "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#"}


def _subdomain_for_city(city: str) -> str:
    key = city.strip().lower()
    if key in CITY_SUBDOMAIN_MAP:
        return CITY_SUBDOMAIN_MAP[key]
    # Best-effort fallback: strip spaces (works for many mid-size cities,
    # e.g. "roundrock" style subdomains aren't guaranteed — verify manually
    # for cities outside the map above).
    return key.replace(" ", "")


def _parse_item(item: ET.Element) -> Optional[Dict[str, Any]]:
    title_el = item.find("title")
    link_el = item.find("link")
    if title_el is None or not title_el.text:
        return None
    title = title_el.text.strip()

    price_match = TITLE_PRICE_RE.search(title)
    br_match = TITLE_BR_RE.search(title)
    sqft_match = TITLE_SQFT_RE.search(title)
    loc_match = TITLE_LOCATION_RE.search(title)

    lat = lon = None
    # Craigslist RSS sometimes exposes <georss:point>lat lon</georss:point>
    point_el = item.find("georss:point", GEO_NS)
    if point_el is not None and point_el.text:
        parts = point_el.text.strip().split()
        if len(parts) == 2:
            try:
                lat, lon = float(parts[0]), float(parts[1])
            except ValueError:
                pass
    if lat is None:
        lat_el = item.find("geo:lat", GEO_NS)
        lon_el = item.find("geo:long", GEO_NS)
        if lat_el is not None and lon_el is not None:
            try:
                lat, lon = float(lat_el.text), float(lon_el.text)
            except (ValueError, TypeError):
                pass

    return {
        "title": title,
        "url": link_el.text.strip() if link_el is not None and link_el.text else "",
        "price": int(price_match.group(1).replace(",", "")) if price_match else None,
        "bhk": f"{br_match.group(1)}BHK" if br_match else "Unknown",
        "bhk_num": int(br_match.group(1)) if br_match else 0,
        "sqft": int(sqft_match.group(1)) if sqft_match else None,
        "location_text": loc_match.group(1) if loc_match else "",
        "lat": lat,
        "lon": lon,
    }


def _scrape_craigslist(
    city: str, locality: str, max_budget: int, min_bhk: int, max_results: int
) -> List[Dict[str, Any]]:
    subdomain = _subdomain_for_city(city)
    url = f"https://{subdomain}.craigslist.org/search/apa"
    params = {"format": "rss"}
    if locality:
        params["query"] = locality
    if max_budget:
        params["max_price"] = max_budget
    if min_bhk:
        params["min_bedrooms"] = min_bhk

    resp = requests.get(url, params=params, headers=HEADERS, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)

    channel = root.find("channel")
    items = channel.findall("item") if channel is not None else root.findall(".//item")

    listings = []
    for item in items:
        parsed = _parse_item(item)
        if not parsed:
            continue
        listings.append(parsed)
        if len(listings) >= max_results:
            break
    return listings


def _fallback_mock_rentals(
    city: str, locality: str, max_budget: int, min_bhk: int, max_results: int
) -> List[Dict[str, Any]]:
    """Reuse the bundled mock sale-listings dataset as a stand-in rental
    dataset (rent estimated at ~0.35% of listed price/month) so the app
    still returns usable, mappable results if scraping fails."""
    listings = _load_listings()
    results = []
    for listing in listings:
        if city and city.lower() not in listing["city"].lower():
            continue
        if locality and locality.lower() not in listing["locality"].lower():
            continue
        est_rent = round(listing["price"] * 0.0035, -1)
        if max_budget and est_rent > max_budget:
            continue
        if min_bhk and listing["bhk_num"] < min_bhk:
            continue
        results.append(
            {
                "title": listing["title"],
                "url": "",
                "price": int(est_rent),
                "bhk": listing["bhk"],
                "bhk_num": listing["bhk_num"],
                "sqft": listing["sqft"],
                "location_text": f"{listing['locality']}, {listing['city']}",
                "lat": None,
                "lon": None,
            }
        )
        if len(results) >= max_results:
            break
    return results


def _enrich_missing_coordinates(listings: List[Dict[str, Any]], fallback_area: str) -> None:
    """For listings without lat/lon (common on Craigslist for privacy),
    geocode their location text (or the overall search area as a last
    resort) via Nominatim so they can still be plotted on the map."""
    for listing in listings:
        if listing.get("lat") is not None and listing.get("lon") is not None:
            continue
        query = listing.get("location_text") or fallback_area
        geo = _geocode_raw(query) if query else None
        if geo and "lat" in geo:
            listing["lat"] = geo["lat"]
            listing["lon"] = geo["lon"]
            listing["geocode_approximate"] = True


@tool("search_rental_listings")
def search_rental_listings(
    city: str, locality: str = "", max_budget: int = 0, min_bhk: int = 0, max_results: int = 8
) -> dict:
    """Find real rental property listings (address/area, BHK, monthly rent)
    for a city and optional locality, using a live web scrape of public
    rental postings, filtered by max monthly budget and minimum bedroom
    count (BHK). Use this whenever the user wants to RENT a home (as
    opposed to search_listings, which is for-sale mock data).

    Returns a dict with a 'listings' list; each listing has title, url,
    price (monthly rent, USD), bhk, sqft, location_text, lat, lon, source.
    Listings missing exact coordinates are approximately geocoded from their
    location text so they can still be shown on a map.
    """
    source = "craigslist_rss"
    try:
        listings = _scrape_craigslist(city, locality, max_budget, min_bhk, max_results)
        if not listings:
            raise ValueError("No live listings parsed")
    except Exception:
        source = "mock_fallback"
        listings = _fallback_mock_rentals(city, locality, max_budget, min_bhk, max_results)

    _enrich_missing_coordinates(listings, fallback_area=f"{locality}, {city}" if locality else city)

    for l in listings:
        l["source"] = source

    return {"listings": listings, "count": len(listings), "source": source}
