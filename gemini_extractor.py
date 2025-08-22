from tools.gemini_wrapper import extract_flight_details
from datetime import datetime
import json

def fix_departure_date_if_needed(date_str):
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        today = datetime.today()
        dt = dt.replace(year=today.year)
        if dt < today:
            dt = dt.replace(year=today.year + 1)
        return dt.strftime("%Y-%m-%d")
    except Exception as e:
        print("⚠️ Error fixing date:", e)
        return date_str

def gemini_extractor_node(state):
    user_input = state["user_input"]
    chat_history = state.get("chat_history", "")
    
    # Build conversation context including current flight data
    conversation_context = chat_history
    if state.get("departure_city"):
        conversation_context += f"\nCurrent departure city: {state.get('departure_city')}"
    if state.get("destination_city"):
        conversation_context += f"\nCurrent destination: {state.get('destination_city')}"
    if state.get("departure_date"):
        conversation_context += f"\nCurrent departure date: {state.get('departure_date')}"
    if state.get("return_date"):
        conversation_context += f"\nCurrent return date: {state.get('return_date')}"
    if state.get("trip_type"):
        conversation_context += f"\nCurrent trip type: {state.get('trip_type')}"
    if state.get("travel_group"):
        conversation_context += f"\nCurrent travel group: {state.get('travel_group')}"
    
    # Add context about what information is still needed
    missing_fields = []
    if not state.get("departure_city"):
        missing_fields.append("departure_city")
    if not state.get("destination_city"):
        missing_fields.append("destination_city")
    if not state.get("departure_date"):
        missing_fields.append("departure_date")
    if state.get("trip_type") == "round-trip" and not state.get("return_date"):
        missing_fields.append("return_date")
    if not state.get("trip_type"):
        missing_fields.append("trip_type")
    if not state.get("travel_group"):
        missing_fields.append("travel_group")
    
    if missing_fields:
        conversation_context += f"\nStill need: {', '.join(missing_fields)}"
    
    # Add the last question asked to provide context for follow-up responses
    if state.get("followup"):
        conversation_context += f"\nLast question asked: {state.get('followup')}"

    result = extract_flight_details(user_input, conversation_context)
    followup = ""
    if "}" in result:
        try:
            # Find the last } in the JSON for more robust extraction
            json_end = result.rfind("}")
            if json_end != -1:
                followup = result[json_end + 1:].strip()
                # Remove any code fences if present
                followup = followup.replace("```", "").strip()
        except Exception as e:
            print("⚠️ Error extracting followup:", e)
    print("🤖 Gemini reply:\n", result)

    flight_data = {}

    # 1) Start with previous state values so vars are always defined
    departure_city   = state.get("departure_city")
    destination_city = state.get("destination_city")
    departure_date   = state.get("departure_date")
    return_date      = state.get("return_date")
    trip_type        = state.get("trip_type")
    travel_group     = state.get("travel_group")
    iata_from        = state.get("iata_from")
    iata_to          = state.get("iata_to")

    # 2) Try to parse JSON and override with any new values
    if "{" in result and "}" in result:
        try:
            json_start = result.index("{")
            json_str = result[json_start:]
            json_str = json_str.split("}\n")[0] + "}" if "}\n" in json_str else json_str.split("}")[0] + "}"
            flight_data = json.loads(json_str)

            if flight_data.get("departure_date"):
                original = flight_data["departure_date"]
                flight_data["departure_date"] = fix_departure_date_if_needed(original)
                print(f"🗓️ Normalized departure_date: {original} → {flight_data['departure_date']}")

            if flight_data.get("return_date"):
                original = flight_data["return_date"]
                flight_data["return_date"] = fix_departure_date_if_needed(original)
                print(f"🗓️ Normalized return_date: {original} → {flight_data['return_date']}")

            # override flattened fields with parsed values when present
            departure_city   = flight_data.get("departure_city")   or departure_city
            destination_city = flight_data.get("destination_city") or destination_city
            departure_date   = flight_data.get("departure_date")   or departure_date
            return_date      = flight_data.get("return_date")      or return_date
            trip_type        = flight_data.get("trip_type")        or trip_type
            travel_group     = flight_data.get("travel_group")     or travel_group
            iata_from        = flight_data.get("iata_from")        or iata_from
            iata_to          = flight_data.get("iata_to")          or iata_to

        except Exception as e:
            print("⚠️ Error parsing Gemini response JSON:", e)
            flight_data = {}

    # 3) Always return flattened fields (now safely defined)
    result_state = {
        "gemini_reply": result,
        "chat_history": chat_history + f"\nUser: {user_input}\nAssistant: {result}",
        "user_input": user_input,
        "flight_data": flight_data,
        "departure_city": departure_city,
        "destination_city": destination_city,
        "departure_date": departure_date,
        "return_date": return_date,
        "trip_type": trip_type,
        "travel_group": travel_group,
        "iata_from": iata_from,
        "iata_to": iata_to,
        "followup":         followup,      # ← add
        "awaiting_followup": False,        # ← clear; checker will set True if still missing
        "final_reply":      followup       # ← Always set final_reply for UI
    }
    
    # Debug: Print what we're returning
    print("🔍 Gemini Extractor returning:")
    print(f"  flight_data: {flight_data}")
    print(f"  departure_city: {departure_city}")
    print(f"  destination_city: {destination_city}")
    print(f"  departure_date: {departure_date}")
    print(f"  return_date: {return_date}")
    print(f"  trip_type: {trip_type}")
    print(f"  travel_group: {travel_group}")
    
    return result_state