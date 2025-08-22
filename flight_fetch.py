# nodes/flight_fetcher.py
from tools.flight_fetcher import fetch_flights, extract_cheapest_flights, fix_departure_date_if_needed

def flight_fetcher_node(state):
    """
    Fetches flight options using SerpAPI and extracts the 3 cheapest flights.
    Triggers retry if either IATA is missing.
    """
    f = state.get("flight_data", {}) or {}

    # ✅ Normalize dates (in-place)
    if f.get("departure_date"):
        original = f["departure_date"]
        f["departure_date"] = fix_departure_date_if_needed(f["departure_date"])
        print(f"🗓️ Fixed departure_date: {original} → {f['departure_date']}")
    if f.get("return_date"):
        original = f["return_date"]
        f["return_date"] = fix_departure_date_if_needed(f["return_date"])
        print(f"🗓️ Fixed return_date: {original} → {f['return_date']}")

    # ✅ Keep cities at ROOT for downstream agents
    if f.get("destination_city"):
        state["destination_city"] = f["destination_city"]
    if f.get("departure_city"):
        state["departure_city"] = f["departure_city"]

    # ✅ Use IATA from flight_data or root; guard before fetch
    dep_iata = f.get("iata_from") or state.get("iata_from")
    dest_iata = f.get("iata_to")   or state.get("iata_to")

    if not dep_iata or not dest_iata:
        print("⚠️ Missing IATA(s) before fetch → trigger retry")
        return {**state, "flight_data": f, "flights": []}  # lets the fetch→retry edge run

    # ✅ Fetch flights
    data = fetch_flights(
        dep_iata=dep_iata,
        dest_iata=dest_iata,
        departure_date=f.get("departure_date"),
        return_date=f.get("return_date")
    )

    # ✅ Extract cheapest (and be robust to errors/None)
    flights = extract_cheapest_flights(data) or []

    # ✅ Re-sync IATA back into flight_data so retry/format see it
    f["iata_from"] = dep_iata
    f["iata_to"]   = dest_iata

    return {
        **state,
        "flight_data": f,
        "flights": flights,
    }
