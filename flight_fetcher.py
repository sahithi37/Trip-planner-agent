# flight_fetcher.py

from serpapi import GoogleSearch
from tools.gemini_wrapper import extract_flight_details
from tools.amadeus_api import resolve_city_to_iata
import json
import os
from datetime import datetime

# Set SerpAPI key
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
if not SERPAPI_KEY:
    raise ValueError("SERPAPI_KEY not found in environment variables")

# ✅ Add this function to fix dates in the past
def fix_departure_date_if_needed(date_str):
    """
    Normalize the date to ensure it's in the future.
    Keeps the month and day the same, updates the year if necessary.
    """
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        today = datetime.today()

        dt = dt.replace(year=today.year)
        if dt < today:
            dt = dt.replace(year=today.year + 1)

        return dt.strftime("%Y-%m-%d")
    except Exception as e:
        print("⚠️ Date fix error:", e)
        return date_str

def fetch_flights(dep_iata, dest_iata, departure_date, return_date):
    params = {
        "engine": "google_flights",
        "departure_id": dep_iata,
        "arrival_id": dest_iata,
        "outbound_date": departure_date,
        "return_date": return_date,
        "type": 2 if not return_date else 1,  # 🔥 This is the fix!
        "currency": "USD",
        "hl": "en",
        "api_key": SERPAPI_KEY
    }
    search = GoogleSearch(params)
    result = search.get_dict()

    # DEBUG: Show full SerpAPI response
    print("🛬 SerpAPI Raw Response:")
    print(json.dumps(result, indent=2))

    return result

def extract_cheapest_flights(data):
    best_flights = data.get("best_flights", [])
    return sorted(best_flights, key=lambda x: x.get("price", float("inf")))[:3]

# # ✅ UPDATED get_flight_info with date fix
# def get_flight_info(user_query):
#     response = extract_flight_details(user_query)

#     try:
#         details = json.loads(response)
#     except json.JSONDecodeError:
#         return {"error": "Gemini failed to return JSON", "raw_response": response}

#     dep_iata = details.get("iata_from") or resolve_city_to_iata(details.get("departure_city", ""))
#     dest_iata = details.get("iata_to") or resolve_city_to_iata(details.get("destination_city", ""))
#     departure_date = details.get("departure_date")
#     return_date = details.get("return_date")

#     # ✅ Normalize dates before using them
#     if departure_date:
#         original = departure_date
#         departure_date = fix_departure_date_if_needed(departure_date)
#         print(f"🗓️ Final departure_date fixed: {original} → {departure_date}")

#     if return_date:
#         original = return_date
#         return_date = fix_departure_date_if_needed(return_date)
#         print(f"🗓️ Final return_date fixed: {original} → {return_date}")

#     if not dep_iata or not dest_iata:
#         return {"error": "Could not resolve IATA codes", "details": details}

#     data = fetch_flights(dep_iata, dest_iata, departure_date, return_date)
#     flights = extract_cheapest_flights(data)
#     return {"flights": flights}

# Optional test
if __name__ == "__main__":
    # Test values
    dep_iata = "JFK"
    dest_iata = "LAX"
    departure_date = "2024-08-10"  # 🔴 Past date (will be fixed)
    return_date = "2024-08-30"

    print("🔍 Testing fetch_flights function...\n")

    try:
        # ✅ Fix dates before test
        departure_date = fix_departure_date_if_needed(departure_date)
        return_date = fix_departure_date_if_needed(return_date)

        data = fetch_flights(dep_iata, dest_iata, departure_date, return_date)
        print("✅ Raw SerpAPI Response:")
        print(json.dumps(data, indent=2))

        flights = extract_cheapest_flights(data)
        print("\n✈️ Cheapest Flights:")
        for f in flights:
            print(json.dumps(f, indent=2))

    except Exception as e:
        print("❌ Error during test:", e)
