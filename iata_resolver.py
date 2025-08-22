from tools.amadeus_api import resolve_city_to_iata, find_nearest_major_airport

def _normalize_city(name: str | None) -> str | None:
    if not name:
        return name
    n = name.strip()
    if n.lower().endswith(" city"):  # "Kuwait City" -> "Kuwait"
        n = n[:-5]
    return n

def iata_resolver_node(state):
    f = state.get("flight_data", {}) or {}

    # Pull from flight_data or root
    dep_city  = f.get("departure_city")   or state.get("departure_city")
    dest_city = f.get("destination_city") or state.get("destination_city")

    # Existing IATAs (don’t overwrite good values)
    existing_from = f.get("iata_from") or state.get("iata_from")
    existing_to   = f.get("iata_to")   or state.get("iata_to")

    # Resolve if missing (normalize “… City”)
    iata_from = existing_from or (resolve_city_to_iata(_normalize_city(dep_city))  if dep_city  else None)
    iata_to   = existing_to   or (resolve_city_to_iata(_normalize_city(dest_city)) if dest_city else None)

    if iata_from: f["iata_from"] = iata_from
    if iata_to:   f["iata_to"]   = iata_to

    # Keep cities at root (for sightseeing/hotel)
    if dest_city: state["destination_city"] = dest_city
    if dep_city:  state["departure_city"] = dep_city

    return {**state, "flight_data": f}

def retry_with_nearby_airport_node(state):
    f = state.get("flight_data", {}) or {}
    flights = state.get("flights", [])
    if flights:
        return {**state, "flight_data": f}

    print("🔁 Retrying with nearby major airports...")

    dep_city  = f.get("departure_city")   or state.get("departure_city")
    dest_city = f.get("destination_city") or state.get("destination_city")

    old_iata_from = f.get("iata_from") or state.get("iata_from")
    old_iata_to   = f.get("iata_to")   or state.get("iata_to")

    # Upgrade DEPARTURE to a bigger hub near the departure city
    new_iata_from = find_nearest_major_airport(dep_city) if dep_city else old_iata_from

    # ARRIVAL: keep existing if present; otherwise resolve (normalized)
    new_iata_to = old_iata_to or (resolve_city_to_iata(_normalize_city(dest_city)) if dest_city else None)

    f["iata_from"] = new_iata_from or old_iata_from
    f["iata_to"]   = new_iata_to   or old_iata_to

    retry_note = (
        f"🔁 No flights found from {old_iata_from} to {old_iata_to}. "
        f"Retrying from nearest major airports: {f['iata_from']} to {f['iata_to']}.\n\n"
    )

    if dest_city: state["destination_city"] = dest_city
    if dep_city:  state["departure_city"] = dep_city

    return {
        **state,
        "flight_data": f,
        "retry_attempted": True,
        "retry_note": retry_note
    }
