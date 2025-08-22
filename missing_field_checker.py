def missing_field_checker_node(state):
    f = state.get("flight_data", {}) or {}
    
    print("🔍 Missing Field Checker - Initial state:")
    print(f"  flight_data: {f}")
    print(f"  root state keys: {list(state.keys())}")
    print(f"  departure_city: {state.get('departure_city')}")
    print(f"  destination_city: {state.get('destination_city')}")
    print(f"  departure_date: {state.get('departure_date')}")
    print(f"  return_date: {state.get('return_date')}")
    print(f"  trip_type: {state.get('trip_type')}")
    print(f"  travel_group: {state.get('travel_group')}")

    # Hydrate from root - always use root state values (even if None)
    if "departure_city" in state:   f["departure_city"] = state["departure_city"]
    if "destination_city" in state: f["destination_city"] = state["destination_city"]
    if "departure_date" in state:   f["departure_date"] = state["departure_date"]
    if "return_date" in state:      f["return_date"] = state["return_date"]
    if "trip_type" in state:        f["trip_type"] = state["trip_type"]
    if "travel_group" in state:     f["travel_group"] = state["travel_group"]
    if "iata_from" in state:        f["iata_from"] = state["iata_from"]
    if "iata_to" in state:          f["iata_to"] = state["iata_to"]
    
    print("🔍 After hydration:")
    print(f"  flight_data: {f}")

    required = ["departure_city", "destination_city", "departure_date", "trip_type", "travel_group"]
    
    # Dynamic trip type detection - check if it's a round trip
    trip_type = (f.get("trip_type") or "").lower()
    if any(round_trip_indicator in trip_type for round_trip_indicator in ["round", "round-trip", "round trip", "return"]):
        required.append("return_date")

    missing = any(not f.get(k) for k in required)
    print("🔍 Missing fields check →", missing)
    
    # Debug: Print all field values
    print("🔍 Field values:")
    for field in required:
        value = f.get(field)
        print(f"  {field}: {value} (missing: {not value})")

    # Check what's specifically missing to provide better follow-up
    missing_fields = [k for k in required if not f.get(k)]
    print(f"🔍 Missing specific fields: {missing_fields}")

    # Use existing followup if available, otherwise create specific message
    followup_message = state.get("followup")
    if not followup_message:
        if "destination_city" in missing_fields:
            followup_message = "What is your destination city?"
        elif "departure_city" in missing_fields:
            followup_message = "Where are you departing from?"
        elif "departure_date" in missing_fields:
            followup_message = "What date would you like to depart?"
        elif "return_date" in missing_fields:
            followup_message = "What is your return date?"
        elif "trip_type" in missing_fields:
            followup_message = "Is this a one-way or round-trip journey?"
        elif "travel_group" in missing_fields:
            followup_message = "Are you traveling solo, with family, or with friends?"
        else:
            followup_message = "May I know your departure city, travel dates, trip type (one-way or round trip), and who you're traveling with?"

    if missing:
        return {
            **state,
            "flight_data": f,
            "missing": True,
            "final_reply": followup_message,
            "awaiting_followup": True,
            # Preserve all individual fields for context
            "departure_city": f.get("departure_city"),
            "destination_city": f.get("destination_city"),
            "departure_date": f.get("departure_date"),
            "return_date": f.get("return_date"),
            "trip_type": f.get("trip_type"),
            "travel_group": f.get("travel_group"),
            "iata_from": f.get("iata_from"),
            "iata_to": f.get("iata_to")
        }

    return {
        **state,
        "flight_data": f,
        "missing": False,
        "awaiting_followup": False,
        "final_reply": "Great! I have all the information I need. Let me search for flights for you.",  # Set final_reply when continuing
        # Preserve all individual fields for context
        "departure_city": f.get("departure_city"),
        "destination_city": f.get("destination_city"),
        "departure_date": f.get("departure_date"),
        "return_date": f.get("return_date"),
        "trip_type": f.get("trip_type"),
        "travel_group": f.get("travel_group"),
        "iata_from": f.get("iata_from"),
        "iata_to": f.get("iata_to")
    }
