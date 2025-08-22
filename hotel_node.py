# nodes/hotel_node.py

from tools.hotel_fetcher import run_hotel_agent

def hotel_agent(state: dict) -> dict:
    """
    LangGraph node for handling hotel recommendations.
    Reuses shared state (destination_city, dates, group), enriches the query if available,
    and persists any newly detected destination from the agent.
    """
    user_input   = state.get("user_input", "") or ""
    chat_history = state.get("chat_history", "") or ""
    flight_data  = state.get("flight_data") or {}

    # Pull from flattened state first; fall back to flight_data
    dest = state.get("destination_city") or flight_data.get("destination_city")
    check_in  = state.get("departure_date") or flight_data.get("departure_date")
    check_out = state.get("return_date")    or flight_data.get("return_date")
    group     = state.get("travel_group")   or flight_data.get("travel_group")

    # Build a natural query the fetcher can understand
    parts = [user_input.strip()]
    if dest and dest.lower() not in user_input.lower():
        parts.append(f"in {dest}")
    if check_in and "check-in" not in user_input.lower():
        parts.append(f"check-in {check_in}")
    if check_out and "check-out" not in user_input.lower():
        parts.append(f"check-out {check_out}")
    if group and group.lower() not in user_input.lower():
        # Dynamic group description based on the actual group value
        if group.lower() == "solo":
            parts.append("for 1 adult")
        elif group.lower() == "family":
            parts.append("family-friendly")
        elif group.lower() == "friends":
            parts.append("good for groups")
        else:
            parts.append(f"for {group}")

    enriched_input = " ".join(p for p in parts if isinstance(p, str) and p)

    # If we don't have a destination yet, just use the raw user_input;
    # run_hotel_agent will try to extract it and return it.
    agent_input = enriched_input if dest else user_input

    # Call your hotel agent (now returns dict with reply + destination)
    out = run_hotel_agent(agent_input, chat_history)

    # Support both dict and legacy string return
    if isinstance(out, dict):
        response = out.get("reply", "")
        new_dest = out.get("destination")
        if new_dest:
            state["destination_city"] = new_dest  # persist for later turns
    else:
        response = out  # legacy behavior

    state["final_reply"] = response
    state["missing"] = False
    return state
