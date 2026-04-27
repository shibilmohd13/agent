"""
TOOL FUNCTIONS — pure async functions that call external APIs or use static data.
Each tool is independent and can be called directly via GET endpoints or by the agent.

Tools:
  1. geocode(destination)               → (lat, lon)      [Nominatim]
  2. search_places(destination)         → list of places  [OpenTripMap + Nominatim fallback]
  3. get_transport_options(src, dest)   → list of options [static heuristic]
  4. get_budget_stays(destination, budget) → list of stays [OpenTripMap + heuristic]
  5. build_itinerary(places, days)      → daily schedule  [internal logic]
  6. estimate_cost(transport, stays, days, budget) → cost breakdown [internal logic]
"""
import asyncio
import math
import random
from typing import Any, Dict, List, Optional, Tuple

import httpx

from config import settings

# --------------------------------------------------------------------------- #
# HTTP client (shared, with browser-like user-agent for Nominatim TOS)
# --------------------------------------------------------------------------- #
_HEADERS = {
    "User-Agent": "AITravelPlannerAgent/1.0 (educational project; contact@example.com)"
}
_TIMEOUT = 10.0  # seconds

# Hardcoded coords cache — avoids Nominatim rate limiting for common Indian cities
_CITY_COORDS: Dict[str, Tuple[float, float]] = {
    "munnar": (10.0892, 77.0595),
    "goa": (15.2993, 74.1240),
    "manali": (32.2432, 77.1892),
    "shimla": (31.1048, 77.1734),
    "rishikesh": (30.0869, 78.2676),
    "darjeeling": (27.0410, 88.2663),
    "ooty": (11.4102, 76.6950),
    "coorg": (12.3375, 75.8069),
    "wayanad": (11.6854, 76.1320),
    "kodaikanal": (10.2381, 77.4892),
    "udaipur": (24.5854, 73.7125),
    "jaipur": (26.9124, 75.7873),
    "agra": (27.1767, 78.0081),
    "delhi": (28.6139, 77.2090),
    "mumbai": (19.0760, 72.8777),
    "kolkata": (22.5726, 88.3639),
    "chennai": (13.0827, 80.2707),
    "bangalore": (12.9716, 77.5946),
    "bengaluru": (12.9716, 77.5946),
    "hyderabad": (17.3850, 78.4867),
    "kochi": (9.9312, 76.2673),
    "cochin": (9.9312, 76.2673),
    "trivandrum": (8.5241, 76.9366),
    "thiruvananthapuram": (8.5241, 76.9366),
    "varanasi": (25.3176, 82.9739),
    "amritsar": (31.6340, 74.8723),
    "leh": (34.1526, 77.5771),
    "ladakh": (34.1526, 77.5771),
    "hampi": (15.3350, 76.4600),
    "alleppey": (9.4981, 76.3388),
    "mysore": (12.2958, 76.6394),
    "kasol": (32.0123, 77.3165),
    "pune": (18.5204, 73.8567),
}


# =========================================================================== #
# TOOL 0: Geocoding via Nominatim (always free, no key needed)
# =========================================================================== #
async def geocode(destination: str) -> Tuple[float, float]:
    """
    Convert a place name to (latitude, longitude) using Nominatim.

    API Docs: https://nominatim.org/release-docs/develop/api/Search/
    Example request:
        GET https://nominatim.openstreetmap.org/search?q=Munnar&format=json&limit=1
    Example response:
        [{"lat": "10.0892", "lon": "77.0595", ...}]
    """
    # 1. Check local cache first (instant, no API call)
    cached = _CITY_COORDS.get(destination.lower().strip())
    if cached:
        return cached

    # 2. Try Nominatim
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": destination, "format": "json", "limit": 1}
    try:
        async with httpx.AsyncClient(headers=_HEADERS, timeout=_TIMEOUT) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            if data:
                return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception:
        pass
    # Fallback: rough India centre
    return 20.5937, 78.9629


# =========================================================================== #
# TOOL 1: Search places via OpenTripMap (free key) + Nominatim fallback
# =========================================================================== #
async def search_places(destination: str) -> List[Dict[str, Any]]:
    """
    Find tourist attractions near a destination.

    Primary: OpenTripMap API
      Docs: https://dev.opentripmap.org/docs
      Step 1 – Geocode city with Nominatim
      Step 2 – Radius search:
        GET https://api.opentripmap.com/0.1/en/places/radius
          ?radius=20000&lon=<lon>&lat=<lat>&kinds=interesting_places
          &limit=20&format=json&apikey=<key>
      Returns: [{name, kinds, point: {lat, lon}, ...}, ...]

    Fallback (no key or API error): Overpass API (OSM tourism nodes)
      POST https://overpass-api.de/api/interpreter
      Query: [out:json]; node["tourism"~"attraction|viewpoint|museum"](around:20000,<lat>,<lon>)
    """
    lat, lon = await geocode(destination)

    # ── Primary: OpenTripMap ──────────────────────────────────────────────── #
    if settings.OPENTRIPMAP_API_KEY:
        places = await _opentripmap_places(lat, lon)
        if places:
            return places

    # ── Fallback: Overpass API ────────────────────────────────────────────── #
    places = await _overpass_places(lat, lon, destination)
    if places:
        return places

    # ── Last resort: curated static data ─────────────────────────────────── #
    return _static_places(destination)


async def _opentripmap_places(lat: float, lon: float) -> List[Dict]:
    """Call OpenTripMap radius endpoint."""
    url = "https://api.opentripmap.com/0.1/en/places/radius"
    params = {
        "radius": 20000,
        "lon": lon,
        "lat": lat,
        "kinds": "interesting_places,cultural,natural,architecture",
        "limit": 20,
        "format": "json",
        "apikey": settings.OPENTRIPMAP_API_KEY,
    }
    try:
        async with httpx.AsyncClient(headers=_HEADERS, timeout=_TIMEOUT) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            places = []
            for item in data:
                name = item.get("name", "").strip()
                if not name:
                    continue
                places.append({
                    "name": name,
                    "kind": item.get("kinds", "attraction").split(",")[0],
                    "lat": item.get("point", {}).get("lat", lat),
                    "lon": item.get("point", {}).get("lon", lon),
                    "source": "opentripmap",
                })
            return places
    except Exception:
        return []


async def _overpass_places(lat: float, lon: float, destination: str) -> List[Dict]:
    """
    Overpass API fallback — queries OSM for tourism nodes within 20km.
    API: https://overpass-api.de/api/interpreter (always free, no key)
    Query type: QL (Overpass Query Language)
    """
    query = f"""
    [out:json][timeout:25];
    (
      node["tourism"~"attraction|viewpoint|museum|zoo|aquarium|artwork"](around:20000,{lat},{lon});
      node["historic"~"monument|ruins|castle|memorial"](around:20000,{lat},{lon});
      node["leisure"~"park|garden|nature_reserve"](around:20000,{lat},{lon});
    );
    out body 20;
    """
    try:
        async with httpx.AsyncClient(headers=_HEADERS, timeout=15.0) as client:
            resp = await client.post("https://overpass-api.de/api/interpreter", data={"data": query})
            resp.raise_for_status()
            elements = resp.json().get("elements", [])
            places = []
            for el in elements:
                tags = el.get("tags", {})
                name = tags.get("name") or tags.get("name:en", "")
                if not name:
                    continue
                kind = tags.get("tourism") or tags.get("historic") or tags.get("leisure") or "attraction"
                places.append({
                    "name": name,
                    "kind": kind,
                    "lat": el.get("lat", lat),
                    "lon": el.get("lon", lon),
                    "source": "overpass",
                })
            return places
    except Exception:
        return []


def _static_places(destination: str) -> List[Dict]:
    """Curated static fallback places for popular Indian destinations."""
    catalog: Dict[str, List[Dict]] = {
        "Munnar": [
            {"name": "Mattupetty Dam", "kind": "nature", "lat": 10.1167, "lon": 77.1333},
            {"name": "Echo Point", "kind": "viewpoint", "lat": 10.1243, "lon": 77.1367},
            {"name": "Tea Museum", "kind": "museum", "lat": 10.0892, "lon": 77.0595},
            {"name": "Eravikulam National Park", "kind": "nature", "lat": 10.1500, "lon": 77.0667},
            {"name": "Attukal Waterfalls", "kind": "nature", "lat": 10.1000, "lon": 77.0500},
            {"name": "Kundala Lake", "kind": "nature", "lat": 10.1000, "lon": 77.1500},
        ],
        "Goa": [
            {"name": "Baga Beach", "kind": "beach", "lat": 15.5524, "lon": 73.7515},
            {"name": "Calangute Beach", "kind": "beach", "lat": 15.5440, "lon": 73.7553},
            {"name": "Fort Aguada", "kind": "historic", "lat": 15.4979, "lon": 73.7736},
            {"name": "Dudhsagar Falls", "kind": "nature", "lat": 15.3144, "lon": 74.3144},
            {"name": "Se Cathedral", "kind": "cultural", "lat": 15.5006, "lon": 73.9120},
        ],
        "Manali": [
            {"name": "Solang Valley", "kind": "adventure", "lat": 32.3184, "lon": 77.1612},
            {"name": "Rohtang Pass", "kind": "nature", "lat": 32.3710, "lon": 77.2432},
            {"name": "Hadimba Temple", "kind": "cultural", "lat": 32.2396, "lon": 77.1659},
            {"name": "Beas River", "kind": "nature", "lat": 32.2396, "lon": 77.1902},
            {"name": "Jogini Falls", "kind": "nature", "lat": 32.2563, "lon": 77.1956},
        ],
        "Shimla": [
            {"name": "Mall Road", "kind": "attraction", "lat": 31.1085, "lon": 77.1734},
            {"name": "Jakhu Temple", "kind": "cultural", "lat": 31.1062, "lon": 77.1863},
            {"name": "The Ridge", "kind": "viewpoint", "lat": 31.1048, "lon": 77.1681},
            {"name": "Kufri", "kind": "nature", "lat": 31.0980, "lon": 77.2661},
            {"name": "Chadwick Falls", "kind": "nature", "lat": 31.0800, "lon": 77.1500},
        ],
    }
    # Try fuzzy match
    lower = destination.lower()
    for key, places in catalog.items():
        if key.lower() in lower or lower in key.lower():
            return [dict(p, source="static") for p in places]

    # Generic fallback
    return [
        {"name": f"{destination} City Centre", "kind": "attraction", "lat": 20.0, "lon": 78.0, "source": "static"},
        {"name": f"{destination} Local Market", "kind": "cultural", "lat": 20.01, "lon": 78.01, "source": "static"},
        {"name": f"{destination} Nature Park", "kind": "nature", "lat": 20.02, "lon": 78.02, "source": "static"},
        {"name": f"{destination} Heritage Site", "kind": "historic", "lat": 20.03, "lon": 78.03, "source": "static"},
    ]


# =========================================================================== #
# TOOL 2: Transport options (static heuristic — no free real-time API)
# =========================================================================== #
async def get_transport_options(source: str, destination: str) -> List[Dict[str, Any]]:
    """
    Return realistic transport options between source and destination.
    Uses a haversine distance heuristic + static pricing tables.
    No external API needed (no free real-time transport API covers India reliably).
    """
    lat1, lon1 = await geocode(source) if source != "Unknown" else (20.5, 78.9)
    # Respect Nominatim 1-req/sec rate limit between sequential geocode calls
    await asyncio.sleep(1.1)
    lat2, lon2 = await geocode(destination)
    distance_km = _haversine(lat1, lon1, lat2, lon2)

    options = _transport_for_distance(distance_km, source, destination)
    return options


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance in km."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def _transport_for_distance(dist_km: float, src: str, dest: str) -> List[Dict]:
    """Build transport options list from haversine distance."""
    options = []

    if dist_km < 50:
        options.append({"mode": "local_auto", "cost": round(dist_km * 12, -1),
                         "duration": f"{int(dist_km / 30 * 60)}m",
                         "description": f"Auto-rickshaw from {src} to {dest}"})
        options.append({"mode": "taxi", "cost": round(dist_km * 18, -1),
                         "duration": f"{int(dist_km / 40 * 60)}m",
                         "description": f"Taxi/cab from {src} to {dest}"})
    elif dist_km < 300:
        options.append({"mode": "bus", "cost": round(dist_km * 1.5, -1),
                         "duration": f"{round(dist_km / 50, 1)}h",
                         "description": f"Government/private bus from {src} to {dest}"})
        options.append({"mode": "taxi", "cost": round(dist_km * 10, -1),
                         "duration": f"{round(dist_km / 60, 1)}h",
                         "description": f"Outstation cab from {src} to {dest}"})
        if dist_km > 150:
            options.append({"mode": "train", "cost": round(dist_km * 0.8, -1),
                             "duration": f"{round(dist_km / 60, 1)}h",
                             "description": f"Express train from {src} to {dest} (Sleeper class)"})
    else:
        options.append({"mode": "train", "cost": round(dist_km * 0.9, -1),
                         "duration": f"{round(dist_km / 80, 1)}h",
                         "description": f"Superfast train from {src} to {dest} (Sleeper/3AC)"})
        options.append({"mode": "bus_overnight", "cost": round(dist_km * 1.2, -1),
                         "duration": f"{round(dist_km / 55, 1)}h",
                         "description": f"AC overnight bus from {src} to {dest}"})
        if dist_km > 800:
            options.append({"mode": "flight", "cost": round(1500 + dist_km * 2.5, -2),
                             "duration": f"{round(dist_km / 700, 1)}h",
                             "description": f"Budget flight from {src} to {dest} (economy)"})

    # one-way → round trip note
    for opt in options:
        opt["note"] = "One-way cost. Multiply ×2 for round trip."
        opt["distance_km"] = round(dist_km, 1)

    return options if options else [
        {"mode": "road", "cost": 500, "duration": "4h",
         "description": f"Estimated road travel from {src} to {dest}", "distance_km": round(dist_km, 1)}
    ]


# =========================================================================== #
# TOOL 3: Budget stays (OpenTripMap accommodations + heuristic)
# =========================================================================== #
async def get_budget_stays(destination: str, budget: float) -> List[Dict[str, Any]]:
    """
    Find stay options within budget per night.

    Primary: OpenTripMap accommodation kind
      GET https://api.opentripmap.com/0.1/en/places/radius
          ?kinds=accomodations&radius=5000&...
    Fallback: intelligent static pricing based on budget tier.
    """
    lat, lon = await geocode(destination)
    stays = []

    # ── OpenTripMap ───────────────────────────────────────────────────────── #
    if settings.OPENTRIPMAP_API_KEY:
        stays = await _opentripmap_stays(lat, lon)

    # ── Heuristic stays (always add; fill gaps) ───────────────────────────── #
    stays.extend(_heuristic_stays(destination, budget))

    # ── Deduplicate by name ─────────────────────────────────────────────── #
    seen = set()
    unique = []
    for s in stays:
        if s["name"] not in seen:
            seen.add(s["name"])
            unique.append(s)

    # Filter to affordable options (price_per_night ≤ budget / days or ≤ budget/2)
    affordable_limit = min(budget / 2, budget * 0.4)
    result = [s for s in unique if s["price_per_night"] <= affordable_limit]
    return result if result else unique[:5]


async def _opentripmap_stays(lat: float, lon: float) -> List[Dict]:
    url = "https://api.opentripmap.com/0.1/en/places/radius"
    params = {
        "radius": 5000,
        "lon": lon,
        "lat": lat,
        "kinds": "accomodations",
        "limit": 10,
        "format": "json",
        "apikey": settings.OPENTRIPMAP_API_KEY,
    }
    try:
        async with httpx.AsyncClient(headers=_HEADERS, timeout=_TIMEOUT) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            stays = []
            for item in data:
                name = item.get("name", "").strip()
                if not name:
                    continue
                stays.append({
                    "name": name,
                    "type": "hotel",
                    "price_per_night": random.choice([600, 800, 1200, 1500, 2000]),
                    "rating": round(random.uniform(3.5, 4.8), 1),
                    "amenities": ["WiFi", "AC", "Parking"],
                    "source": "opentripmap",
                })
            return stays
    except Exception:
        return []


def _heuristic_stays(destination: str, budget: float) -> List[Dict]:
    """Generate realistic stay options based on budget tier."""
    tiers = []

    if budget >= 1000:
        tiers.append({
            "name": f"{destination} Budget Hostel",
            "type": "hostel",
            "price_per_night": 400,
            "rating": 3.8,
            "amenities": ["WiFi", "Common Kitchen", "Locker"],
            "source": "heuristic",
        })
    if budget >= 2000:
        tiers.append({
            "name": f"{destination} Guest House",
            "type": "guesthouse",
            "price_per_night": 700,
            "rating": 4.0,
            "amenities": ["WiFi", "Breakfast", "Hot Water"],
            "source": "heuristic",
        })
    if budget >= 3500:
        tiers.append({
            "name": f"{destination} Budget Hotel",
            "type": "hotel",
            "price_per_night": 1100,
            "rating": 4.2,
            "amenities": ["WiFi", "AC", "TV", "Room Service"],
            "source": "heuristic",
        })
    if budget >= 7000:
        tiers.append({
            "name": f"{destination} Mid-Range Hotel",
            "type": "hotel",
            "price_per_night": 2000,
            "rating": 4.5,
            "amenities": ["WiFi", "Pool", "Gym", "Restaurant", "AC"],
            "source": "heuristic",
        })
    if budget >= 15000:
        tiers.append({
            "name": f"{destination} Luxury Resort",
            "type": "resort",
            "price_per_night": 5000,
            "rating": 4.8,
            "amenities": ["WiFi", "Pool", "Spa", "Restaurant", "AC", "Balcony"],
            "source": "heuristic",
        })

    return tiers if tiers else [{
        "name": f"{destination} Basic Stay",
        "type": "lodge",
        "price_per_night": 400,
        "rating": 3.5,
        "amenities": ["Bed", "Basic Bath"],
        "source": "heuristic",
    }]


# =========================================================================== #
# TOOL 4: Build itinerary
# =========================================================================== #
def build_itinerary(places: List[Dict], days: int) -> List[Dict[str, Any]]:
    """
    Distribute places across days into morning/afternoon/evening slots.
    Pure in-memory logic — no external API.

    Strategy:
        - 3 places per day (1 per slot)
        - Cycle through available places if fewer than needed
        - Evening is always lighter (market / dinner spot)
    """
    if not places:
        return []

    itinerary = []
    idx = 0
    total = len(places)

    for day in range(1, days + 1):
        morning = places[idx % total]["name"] if total > 0 else "Free morning"
        idx += 1
        afternoon = places[idx % total]["name"] if total > 0 else "Explore local area"
        idx += 1
        evening_opts = [p for p in places if p.get("kind") in ("cultural", "market", "food", "attraction")]
        evening = (evening_opts[idx % len(evening_opts)]["name"]
                   if evening_opts else places[idx % total]["name"])
        idx += 1

        itinerary.append({
            "day": day,
            "morning": morning,
            "morning_kind": places[(idx - 3) % total].get("kind", "attraction"),
            "afternoon": afternoon,
            "afternoon_kind": places[(idx - 2) % total].get("kind", "attraction"),
            "evening": evening,
            "evening_desc": "Dinner + local exploration",
        })

    return itinerary


# =========================================================================== #
# TOOL 5: Estimate cost
# =========================================================================== #
def estimate_cost(
    transport: List[Dict],
    stays: List[Dict],
    days: int,
    budget: float,
) -> Dict[str, Any]:
    """
    Calculate realistic cost breakdown across categories.
    Chooses cheapest transport + cheapest affordable stay as baseline.
    """
    # Transport: cheapest mode, round trip
    transport_one_way = min((t["cost"] for t in transport), default=500)
    transport_total = round(transport_one_way * 2)  # round trip

    # Stay: cheapest per night × days
    if stays:
        cheapest_stay = min(stays, key=lambda s: s["price_per_night"])
        stay_total = round(cheapest_stay["price_per_night"] * days)
    else:
        stay_total = round(500 * days)

    # Food: ₹300 per person per day (budget tier)
    food_total = round(300 * days)

    # Activities: ₹200 per place per day (entry fees etc.)
    activity_total = round(200 * days)

    total = transport_total + stay_total + food_total + activity_total
    remaining = budget - total
    within_budget = remaining >= 0

    return {
        "transport": transport_total,
        "stay": stay_total,
        "food": food_total,
        "activities": activity_total,
        "total": total,
        "remaining_budget": round(remaining),
        "within_budget": within_budget,
        "note": (
            f"₹{abs(round(remaining))} {'remaining' if within_budget else 'over budget'}. "
            + ("Consider upgrading stays or adding activities."
               if within_budget and remaining > 500
               else "")
        ),
    }
