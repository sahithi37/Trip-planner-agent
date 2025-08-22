# amadeus_api.py
import requests
import os
import math
from functools import lru_cache
from dotenv import load_dotenv

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get API credentials from environment
AMADEUS_CLIENT_ID = os.getenv("AMADEUS_CLIENT_ID")
AMADEUS_CLIENT_SECRET = os.getenv("AMADEUS_CLIENT_SECRET")

if not AMADEUS_CLIENT_ID or not AMADEUS_CLIENT_SECRET:
    raise ValueError("AMADEUS_CLIENT_ID and AMADEUS_CLIENT_SECRET must be set in environment variables")

def get_access_token():
    url = "https://test.api.amadeus.com/v1/security/oauth2/token"
    payload = {
        "grant_type": "client_credentials",
        "client_id": AMADEUS_CLIENT_ID,
        "client_secret": AMADEUS_CLIENT_SECRET
    }
    res = requests.post(url, data=payload)
    return res.json().get("access_token")

def _normalize_city_query(q: str | None) -> str | None:
    if not q:
        return q
    q = q.strip()
    if q.lower().endswith(" city"):
        q = q[:-5]
    return q

def resolve_city_to_iata(city_name):
    token = get_access_token()
    base_url = "https://test.api.amadeus.com/v1/reference-data/locations"
    headers = {"Authorization": f"Bearer {token}"}

    q = _normalize_city_query(city_name)
    
    # Dynamic city resolution - search both CITY and AIRPORT types
    for subtype in ["CITY", "AIRPORT"]:
        params = {"keyword": q.title(), "subType": subtype, "page[limit]": 10}
        res = requests.get(base_url, headers=headers, params=params)

        print(f"🔍 Request URL: {res.url}")
        print(f"📥 Status Code: {res.status_code}")
        print(f"📦 Raw Response: {res.text}")

        try:
            data = res.json().get("data", [])
            if data:
                # Score and rank results by relevance
                scored_results = []
                for item in data:
                    score = 0
                    name = (item.get("name") or "").lower()
                    detailed_name = (item.get("detailedName") or "").lower()
                    
                    # Exact match gets highest score
                    if q.lower() == name or q.lower() in detailed_name.lower():
                        score += 10
                    # Partial match gets medium score
                    elif q.lower() in name or q.lower() in detailed_name.lower():
                        score += 5
                    
                    # Prefer items with IATA codes
                    if item.get("iataCode"):
                        score += 3
                    
                    # Prefer items with geo coordinates
                    if item.get("geoCode"):
                        score += 2
                    
                    # Prefer cities over airports for general queries
                    if subtype == "CITY":
                        score += 1
                    
                    scored_results.append((item, score))
                
                # Sort by score (highest first) and return best match
                if scored_results:
                    scored_results.sort(key=lambda x: x[1], reverse=True)
                    best_match = scored_results[0][0]
                    print(f"🏆 Best match: {best_match.get('name')} ({best_match.get('iataCode')}) with score {scored_results[0][1]}")
                    return best_match["iataCode"]
                    
        except Exception as e:
            print(f"❌ JSON parsing error: {e}")
    
    return None


# Find nearest major airport (by traveler score)


# You already have this
# def get_access_token(): ...

def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0088
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon/2)**2)
    return 2 * R * math.asin(math.sqrt(a))

@lru_cache(maxsize=256)
def _amadeus_city_lookup(city_query):
    token = get_access_token()
    url = "https://test.api.amadeus.com/v1/reference-data/locations"
    q = _normalize_city_query(city_query)
    params = {
        "keyword": q,
        "subType": "CITY",
        "view": "FULL",
        "page[limit]": 10
    }
    res = requests.get(url, headers={"Authorization": f"Bearer {token}"}, params=params)

    if res.status_code != 200:
        print(f"❌ City lookup error: {res.status_code} - {res.text}")
        return None

    items = res.json().get("data", [])
    if not items:
        print(f"⚠️ No city match for '{city_query}'")
        return None

    # Prefer items that have geoCode and (optionally) an IATA code
    def city_score(item):
        score = 0
        if item.get("iataCode"): score += 2
        if item.get("geoCode"): score += 3
        # Prefer exact/close name match by length difference
        name = (item.get("detailedName") or item.get("name") or "").lower()
        score -= abs(len(name) - len(city_query.lower())) * 0.01
        return -score  # for sorting ascending -> better first

    items.sort(key=city_score)
    best = items[0]
    gc = best.get("geoCode") or {}
    if "latitude" not in gc or "longitude" not in gc:
        print(f"⚠️ City found but missing geoCode for '{city_query}'")
        return None

    return {
        "name": best.get("name") or city_query,
        "iataCode": best.get("iataCode"),
        "lat": gc["latitude"],
        "lon": gc["longitude"]
    }

def _airports_near(lat, lon, radius_km=200):
    """
    Query airports near lat/lon within radius_km using Amadeus 'nearest airports' endpoint.
    Returns list of airport dicts.
    """
    token = get_access_token()
    url = "https://test.api.amadeus.com/v1/reference-data/locations/airports"
    params = {
        "latitude": lat,
        "longitude": lon,
        "radius": radius_km,  # km
        "page[limit]": 20
    }
    res = requests.get(url, headers={"Authorization": f"Bearer {token}"}, params=params)
    if res.status_code != 200:
        print(f"❌ Airports-near error: {res.status_code} - {res.text}")
        return []
    return res.json().get("data", [])

def _pick_best_airport(city_lat, city_lon, airports, min_traveler_score=1):
    """
    Choose the 'major' airport: highest travelers.score, breaking ties by distance.
    If no airport has score >= min_traveler_score, use any with score>0; else nearest by distance.
    """
    scored = []
    for a in airports:
        code = a.get("iataCode")
        gc = a.get("geoCode") or {}
        alat, alon = gc.get("latitude"), gc.get("longitude")
        if not code or alat is None or alon is None:
            continue
        dist = haversine_km(city_lat, city_lon, alat, alon)
        tscore = (a.get("analytics") or {}).get("travelers", {}).get("score", 0)
        scored.append((code, tscore, dist, a))

    if not scored:
        return None

    # 1) Prefer airports with score >= min_traveler_score
    tier1 = [x for x in scored if x[1] >= min_traveler_score]
    if tier1:
        tier1.sort(key=lambda x: (-x[1], x[2]))  # high score, then closer
        return tier1[0][0]

    # 2) Else any with score > 0
    tier2 = [x for x in scored if x[1] > 0]
    if tier2:
        tier2.sort(key=lambda x: (-x[1], x[2]))
        return tier2[0][0]

    # 3) Else nearest by distance
    scored.sort(key=lambda x: x[2])
    return scored[0][0]

def find_nearest_major_airport(city_query, min_traveler_score=1, radii_km=(100, 200, 300, 500)):
    """
    Resolve 'New Haven, CT' -> JFK (or BDL) without hardcoding:
      - Geocode the city via Amadeus
      - Query airports in expanding radii
      - Prefer high 'analytics.travelers.score', then nearest
    Returns IATA code string or None.
    """
    # 1) Resolve city to coordinates
    city = _amadeus_city_lookup(city_query)
    if not city:
        return None
    lat, lon = city["lat"], city["lon"]

    # 2) Expand search radius until we have a good candidate
    for r in radii_km:
        airports = _airports_near(lat, lon, radius_km=r)
        if not airports:
            continue
        best = _pick_best_airport(lat, lon, airports, min_traveler_score=min_traveler_score)
        if best:
            print(f"✅ Major airport near '{city_query}' (≤{r}km): {best}")
            return best

    # 3) Last resort: query with a very large radius and pick nearest
    airports = _airports_near(lat, lon, radius_km=800)
    best = _pick_best_airport(lat, lon, airports, min_traveler_score=0)
    if best:
        print(f"⚠️ Using nearest airport (no analytics score threshold) near '{city_query}': {best}")
        return best

    print(f"❌ No airport found near '{city_query}'")
    return None


    
if __name__ == "__main__":
    city = "Mumbai"
    iata = resolve_city_to_iata(city)
    print(f"{city} → {iata}")
