def response_formatter_node(state):
    """
    Formats the flight results into a human-readable message.
    Includes retry note if fallback airports were used.
    """

    # ✅ Always sync destination and departure to root level for later agents
    f = state.get("flight_data", {}) or {}
    if f.get("destination_city"):
        state["destination_city"] = f["destination_city"]
    if f.get("departure_city"):
        state["departure_city"] = f["departure_city"]

    flights = state.get("flights", [])
    retry_note = state.get("retry_note", "")

    # No flights branch
    if not flights:
        reply = "❌ Sorry, no flights found for your route."
        state["final_reply"] = reply
        state["chat_history"] = (state.get("chat_history", "") + "\nAssistant: " + reply)
        return {**state}

    # Build reply
    reply = retry_note
    reply += f"✅ Flights from **{f.get('departure_city', 'Unknown')}** to **{f.get('destination_city', 'Unknown')}**:\n\n"

    for flight in flights:
        flight_info = flight.get("flights", [{}])
        airline = flight_info[0].get("airline", "Unknown Airline")
        departure = flight_info[0].get("departure_airport", {}).get("time", "N/A")
        arrival = flight_info[-1].get("arrival_airport", {}).get("time", "N/A")
        price = flight.get("price", "N/A")
        reply += (
            f"✈️ **{airline}**\n"
            f"🕓 Departure: {departure}\n"
            f"🛬 Arrival: {arrival}\n"
            f"💰 Price: ${price:,}\n"
            f"---\n"
        )

    # ✅ Set final reply and append to chat history
    state["final_reply"] = reply
    state["chat_history"] = (state.get("chat_history", "") + "\nAssistant: " + reply)
    print("📌 FORMAT sets dest | root:", state.get("destination_city"),
      "| flight_data:", state.get("flight_data", {}).get("destination_city"))


    return {
  **state,
  "final_reply": reply,
  "awaiting_followup": False,
  "followup": ""
}