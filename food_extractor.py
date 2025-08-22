from tools.food_fetcher import extract_food_details
import json
import re
from tools.gemini_utils import get_gemini_model

# Get shared Gemini model instance
model = get_gemini_model()

def gemini_food_extractor_node(state: dict) -> dict:
    user_input   = state["user_input"]
    chat_history = state.get("chat_history", "")

    # If user says "there", we can hint a default city from the current trip
    default_city = state.get("destination_city") or state.get("food_city") or ""

    resp = extract_food_details(user_input, chat_history, default_city)
    print("🍽️ Gemini Food reply:\n", resp)

    # Split JSON vs follow-up (same pattern as flights)
    followup = ""
    if "}" in resp:
        try:
            followup = resp.split("}", 1)[1].strip()
            # strip code fences if any
            followup = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", followup).strip()
            print(f"🍽️ Extracted followup: '{followup}'")
        except Exception as e:
            print("⚠️ Error extracting food followup:", e)

    food_data = {}
    try:
        js = resp[resp.index("{") : resp.index("}") + 1]
        food_data = json.loads(js)
        print(f"🍽️ Parsed food_data: {food_data}")
    except Exception as e:
        print("⚠️ Food JSON parse error:", e)

    # Smart context merging: use Gemini to detect modifications
    modification_prompt = f"""
You are a dining assistant. The user has provided restaurant preferences.

Previous context:
- City: {state.get('food_city') or state.get('destination_city') or 'None'}
- Cuisine: {state.get('cuisine') or 'None'}
- Price: {state.get('price_level') or 'None'}

User's latest input: "{user_input}"

Determine if this input is:
1. A modification of previous preferences (changing city, cuisine, etc.)
2. A completely new request

Respond with only one word:
- "modify" if this modifies previous preferences
- "new" if this is a completely new request
"""
    
    try:
        # Use Gemini to detect if this is a modification
        modification_response = model.generate_content(modification_prompt).text.strip().lower()
        is_modification = modification_response == "modify"
        print(f"🔄 Modification detection: {modification_response}")
    except Exception as e:
        print(f"⚠️ Modification detection failed: {e}, assuming new request")
        is_modification = False
    
    if is_modification:
        # For modifications, merge new data with existing context
        print("🔄 Context modification detected - merging with previous context")
        
        # Get previous context
        previous_city = state.get("food_city") or state.get("destination_city")
        previous_cuisine = state.get("cuisine")
        previous_price = state.get("price_level")
        previous_dietary = state.get("dietary")
        previous_meal_time = state.get("meal_time")
        previous_party_size = state.get("party_size")
        
        print(f"🔄 Previous context:")
        print(f"  City: {previous_city}")
        print(f"  Cuisine: {previous_cuisine}")
        print(f"  Price: {previous_price}")
        
        # Merge: new data overrides old, missing fields stay the same
        merged_city = food_data.get("food_city") if food_data.get("food_city") else previous_city
        merged_cuisine = food_data.get("cuisine") if food_data.get("cuisine") else previous_cuisine
        merged_price = food_data.get("price_level") if food_data.get("price_level") else previous_price
        merged_dietary = food_data.get("dietary") if food_data.get("dietary") else previous_dietary
        merged_meal_time = food_data.get("meal_time") if food_data.get("meal_time") else previous_meal_time
        merged_party_size = food_data.get("party_size") if food_data.get("party_size") else previous_party_size
        
        print(f"🔄 Context merge result:")
        print(f"  City: {previous_city} → {merged_city}")
        print(f"  Cuisine: {previous_cuisine} → {merged_cuisine}")
        print(f"  Price: {previous_price} → {merged_price}")
        
        # Update food_data with merged values
        food_data = {
            "food_city": merged_city,
            "cuisine": merged_cuisine,
            "price_level": merged_price,
            "dietary": merged_dietary,
            "meal_time": merged_meal_time,
            "party_size": merged_party_size
        }
    else:
        print("🆕 New request detected - no context merging needed")
    
    # Flatten to root for easy access
    food_city  = food_data.get("food_city") or default_city or None
    cuisine    = food_data.get("cuisine")
    dietary    = food_data.get("dietary")
    price_lvl  = food_data.get("price_level")
    meal_time  = food_data.get("meal_time")
    party_size = food_data.get("party_size")
    
    # If we extracted a food city, also set it as destination_city for other workflows
    destination_city = None
    if food_city and food_city.lower() != "unknown":
        destination_city = food_city
    
    print(f"🍽️ Flattened fields:")
    print(f"  food_city: {food_city}")
    print(f"  cuisine: {cuisine}")
    print(f"  destination_city: {destination_city}")
    print(f"  followup: {followup}")

    return {
        "intent": "food",
        "pending_intent": "food",  # so router can force food path during follow-ups
        "food_data": food_data,
        "food_city": food_city,
        "cuisine": cuisine,
        "dietary": dietary,
        "price_level": price_lvl,
        "meal_time": meal_time,
        "party_size": party_size,
        "followup": followup,
        "awaiting_followup": False,  # checker will flip to True if required fields missing
        "chat_history": chat_history + f"\nUser: {user_input}\nAssistant: {resp}",
        "gemini_reply": resp,
        "destination_city": destination_city,  # Share with other workflows
        "final_reply": followup  # Always set final_reply for UI
    }
