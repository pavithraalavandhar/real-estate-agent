"""
India rental listings tool — Tavily edition.

Replaces the old Craigslist-RSS scraper (`rental_scraper_tool.py`), which
only makes sense for US cities. This tool fans out to four rental portals —
99acres, MagicBricks, NoBroker, and Housing.com — one Tavily web search per
site (each restricted to that site's domain via `include_domains`), runs
them in parallel, extracts a common schema out of each result's title/text
snippet, and merges the results. Any site that fails (no key configured,
rate limit, network error, nothing parseable) is skipped silently and
flagged in `errors`; if every site fails (or no Tavily key is configured at
all) we fall back to the bundled mock dataset so the app keeps working
end-to-end.

SETUP
-----
1. Sign up at https://app.tavily.com and grab your API key from the
   dashboard.
2. Put it in backend/.env as TAVILY_API_KEY=tvly-xxx
3. Unlike a dedicated scraper actor, Tavily returns a search-engine style
   text snippet per result rather than structured fields — there's no
   per-site input schema to keep in sync with the portal's own site. The
   trade-off is that price/BHK/sqft extraction below is done with regexes
   over that snippet, so it's best-effort and can miss or misparse listings
   whose snippet doesn't include the numbers, and could match unrelated
   pages within a site's domain (search-result-page noise, etc). Treat
   the four site-level extractors as reasonable defaults, not verified
   contracts — spot check a few real queries before relying on this for
   client-facing results, and adjust the regexes in `_normalize_row` (or
   swap `search_depth` to "advanced" for richer snippets) if a site's
   pages format prices/BHK differently than expected.
4. Tavily bills per API call, not per row returned. This tool intentionally
   over-fetches per site (see PER_SITE_FETCH_MULTIPLIER/FLOOR below) so a
   sparsely-indexed portal isn't starved by a well-indexed one during
   merging — the call count itself stays at exactly 4 (one per site) per
   `search_rental_listings` invocation regardless.
5. If a specific portal (e.g. 99acres, NoBroker) is consistently returning
   zero results even with a valid key, check that site's entry in the
   returned `sources` dict — a `count` of 0 with `error: null` usually means
   Tavily's search index just has few/no pages for that domain (common for
   bot-blocking or JS-heavy portals), not a bug in this tool. `search_depth`
   can be bumped to "advanced" in tavily_client.search() for deeper index
   reach, at 2x the credit cost per call.
"""
import concurrent.futures
import hashlib
import re
from typing import Any, Dict, List, Optional

from langchain_core.tools import tool

from app.config import settings
from app.tools.tavily_client import TavilyNotConfigured, search
from app.tools.nominatim_tool import _geocode_raw
from app.tools.listings_tool import _load_listings


# Kept well under the frontend's request timeout (see frontend-react/src/api/client.js).
# All 4 sites run in parallel, so total tool latency is roughly this value, not 4x it —
# but it must still leave headroom for the LLM's own round trips before the user-facing
# timeout fires. If a site is slower than this, it's simply marked as errored for this
# turn and skipped (see _run_one_site) — the agent still gets a fast, usable answer from
# whichever sites did respond, or the mock fallback if none did.
REQUEST_TIMEOUT = 20


# ---------------------------------------------------------------------------
# Extraction regexes shared across sites — best-effort parsing of Tavily's
# free-text title/content snippets (portals don't hand us structured JSON
# the way an Apify actor would).
# ---------------------------------------------------------------------------
PRICE_RE = re.compile(r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d+)?)\s*(K|L|Lakh|Lac)?", re.IGNORECASE)
BHK_RE = re.compile(r"(\d+)\s*[- ]?BHK", re.IGNORECASE)
SQFT_RE = re.compile(r"(\d+)\s*(?:sq\.?\s?ft|sqft|sq\.?\s?feet)", re.IGNORECASE)


def _parse_price(text: str) -> Optional[int]:
    match = PRICE_RE.search(text or "")
    if not match:
        return None
    raw, suffix = match.group(1).replace(",", ""), (match.group(2) or "").lower()
    try:
        value = float(raw)
    except ValueError:
        return None
    if suffix == "k":
        value *= 1_000
    elif suffix in ("l", "lakh", "lac"):
        value *= 100_000
    return int(value)


def _parse_bhk(text: str) -> int:
    match = BHK_RE.search(text or "")
    return int(match.group(1)) if match else 0


def _parse_sqft(text: str) -> Optional[int]:
    match = SQFT_RE.search(text or "")
    return int(match.group(1)) if match else None


def _normalize_row(row: Dict[str, Any], city: str, locality: str) -> Optional[Dict[str, Any]]:
    """Turn one Tavily search result into our common listing schema."""
    title = row.get("title") or ""
    content = row.get("content") or ""
    combined = f"{title} {content}"
    url = row.get("url") or ""
    if not url or not title:
        return None

    bhk_num = _parse_bhk(combined)
    return {
        "title": title.strip(),
        "url": url,
        "price": _parse_price(combined),
        "bhk": f"{bhk_num}BHK" if bhk_num else "Unknown",
        "bhk_num": bhk_num,
        "sqft": _parse_sqft(combined),
        "location_text": ", ".join(filter(None, [locality, city])),
        "lat": None,
        "lon": None,
    }


def _build_query(site_label: str, city: str, locality: str, max_budget: int, min_bhk: int) -> str:
    parts = [f"{site_label} flats for rent"]
    if min_bhk:
        parts.append(f"{min_bhk}BHK")
    if locality:
        parts.append(f"in {locality}, {city or 'India'}")
    else:
        parts.append(f"in {city or 'India'}")
    if max_budget:
        parts.append(f"under {max_budget} rent per month")
    return " ".join(parts)


SITES: List[Dict[str, Any]] = [
    {"key": "99acres", "label": "99acres", "domains": ["99acres.com"]},
    {"key": "magicbricks", "label": "MagicBricks", "domains": ["magicbricks.com"]},
    {"key": "nobroker", "label": "NoBroker", "domains": ["nobroker.in"]},
    {"key": "housing", "label": "Housing.com", "domains": ["housing.com"]},
]


# Ask each site for more than the final display count before merging. Tavily's
# index coverage varies a lot by site (some portals block crawlers or are
# heavy JS SPAs and simply have few pages indexed), so requesting only
# `max_results` per site means a well-indexed site can supply the entire
# final list on its own while a sparsely-indexed site never gets a chance to
# contribute — fetching extra headroom per site and then merging fairly
# (see _merge_round_robin) fixes that.
PER_SITE_FETCH_MULTIPLIER = 3
PER_SITE_FETCH_FLOOR = 10


def _run_one_site(
    site: Dict[str, Any], city: str, locality: str, max_budget: int, min_bhk: int, max_results: int
) -> Dict[str, Any]:
    if not settings.tavily_api_key:
        return {"site": site["key"], "listings": [], "error": "TAVILY_API_KEY is not set"}
    try:
        query = _build_query(site["label"], city, locality, max_budget, min_bhk)
        fetch_count = max(PER_SITE_FETCH_FLOOR, max_results * PER_SITE_FETCH_MULTIPLIER)
        raw_rows = search(
            query,
            include_domains=site["domains"],
            max_results=fetch_count,
            timeout=REQUEST_TIMEOUT,
        )
        listings = []
        for row in raw_rows:
            normalized = _normalize_row(row, city, locality)
            if normalized:
                normalized["source"] = site["key"]
                listings.append(normalized)
        return {"site": site["key"], "listings": listings, "error": None}
    except TavilyNotConfigured as e:
        return {"site": site["key"], "listings": [], "error": str(e)}
    except Exception as e:
        return {"site": site["key"], "listings": [], "error": f"{type(e).__name__}: {e}"}


def _fallback_mock_rentals(city: str, locality: str, max_budget: int, min_bhk: int, max_results: int) -> List[Dict[str, Any]]:
    """Bundled mock dataset (USD, US cities) as a last-resort stand-in so the
    app still returns something mappable if every Tavily call fails/is
    unconfigured. Replace `data/mock_listings.json` with an India-flavored
    (INR, Indian cities) dataset if you want the fallback to feel local too —
    that file is unrelated to the Tavily wiring itself."""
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
                "source": "mock_fallback",
            }
        )
        if len(results) >= max_results:
            break
    return results


def _merge_round_robin(per_site_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Interleave each site's listings one-at-a-time (site A, B, C, D, A, B...)
    instead of concatenating whole lists back to back. Without this, whichever
    site's thread happens to finish first and/or returns the most rows can
    fill the entire final (truncated) list on its own, silently starving
    sites that did return real results."""
    queues = [list(r["listings"]) for r in per_site_results]
    merged: List[Dict[str, Any]] = []
    while any(queues):
        for q in queues:
            if q:
                merged.append(q.pop(0))
    return merged


def _jitter_offset(seed: str, max_deg: float = 0.006) -> "tuple[float, float]":
    """Small deterministic pseudo-random offset (~0-650m at Indian
    latitudes) derived from a stable seed (e.g. listing url/title), so the
    same listing always lands at the same jittered point across requests."""
    digest = hashlib.md5(seed.encode("utf-8")).hexdigest()
    dx = (int(digest[:8], 16) / 0xFFFFFFFF - 0.5) * 2 * max_deg
    dy = (int(digest[8:16], 16) / 0xFFFFFFFF - 0.5) * 2 * max_deg
    return dx, dy


def _enrich_missing_coordinates(listings: List[Dict[str, Any]], fallback_area: str) -> None:
    # Multiple listings very commonly share the same locality-level
    # location_text (Tavily's snippets rarely give us a distinct street
    # address per listing), which means they'd all geocode to the exact
    # same point and stack invisibly on top of each other on the map. Track
    # how many listings we've already placed at each query so repeats get a
    # small deterministic jitter instead of overlapping exactly.
    seen_count: Dict[str, int] = {}
    for listing in listings:
        if listing.get("lat") is not None and listing.get("lon") is not None:
            continue
        query = listing.get("location_text") or fallback_area
        geo = _geocode_raw(query) if query else None
        if geo and "lat" in geo:
            lat, lon = geo["lat"], geo["lon"]
            occurrence = seen_count.get(query, 0)
            seen_count[query] = occurrence + 1
            if occurrence > 0:
                # Not the first listing at this locality-level point — jitter
                # it so it's visible as a separate pin. Seed includes the
                # occurrence index so even listings with an identical
                # title/url still spread out rather than re-colliding.
                seed = f"{listing.get('url') or listing.get('title') or query}:{occurrence}"
                dx, dy = _jitter_offset(seed)
                lat, lon = lat + dx, lon + dy
            listing["lat"] = lat
            listing["lon"] = lon
            listing["geocode_approximate"] = True


@tool("search_rental_listings")
def search_rental_listings(
    city: str, locality: str = "", max_budget: int = 0, min_bhk: int = 0, max_results: int = 8
) -> dict:
    """Find real rental property listings (locality, BHK, monthly rent in
    INR) for an Indian city and optional locality, pulled live from
    99acres, MagicBricks, NoBroker, and Housing.com via Tavily web search run
    in parallel. Use this whenever the user wants to RENT a home in India (as
    opposed to search_listings, which is for-sale mock data).

    Returns a dict with a 'listings' list (title, url, price [monthly rent,
    INR], bhk, sqft, location_text, lat, lon, source), plus 'count' and a
    per-site 'sources' breakdown so you can tell the user which portals
    actually returned data this time.
    """
    per_site_results: List[Dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=len(SITES)) as pool:
        futures = [
            pool.submit(_run_one_site, site, city, locality, max_budget, min_bhk, max_results)
            for site in SITES
        ]
        for f in concurrent.futures.as_completed(futures):
            per_site_results.append(f.result())

    sources_summary = {}
    for r in per_site_results:
        sources_summary[r["site"]] = {"count": len(r["listings"]), "error": r["error"]}

    all_listings = _merge_round_robin(per_site_results)

    if not all_listings:
        all_listings = _fallback_mock_rentals(city, locality, max_budget, min_bhk, max_results)
        sources_summary["mock_fallback"] = {"count": len(all_listings), "error": None}

    all_listings = all_listings[:max_results] if max_results else all_listings
    _enrich_missing_coordinates(all_listings, fallback_area=f"{locality}, {city}" if locality else city)

    return {
        "listings": all_listings,
        "count": len(all_listings),
        "sources": sources_summary,
    }
