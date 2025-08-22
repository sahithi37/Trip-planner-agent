import re

def food_missing_checker_node(state: dict) -> dict:
    # Pull from extractor or fall back to trip city
    food_city = (state.get("food_city") or state.get("destination_city") or "").strip()
    cuisine   = (state.get("cuisine") or "").strip()

    print(f"🔍 Food Missing Checker Debug:")
    print(f"  Food City: '{food_city}'")
    print(f"  Cuisine: '{cuisine}'")
    print(f"  State keys: {list(state.keys())}")

    # Required fields
    missing_required = (not food_city) or (not cuisine) or (cuisine.lower() == "unknown")
    
    print(f"  Missing Required: {missing_required}")

    # Use ONLY Gemini's food follow-up (from the food extractor)
    followup = (state.get("followup") or "").strip()  # Fixed: was looking for food_followup
    # Strip accidental code fences/backticks if any
    followup = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", followup).strip()
    
    print(f"  Followup: '{followup}'")

    if missing_required:
        print(f"  → Setting food_missing=True")
        # Extract destination city from food_city if it's not "unknown"
        destination_city = None
        if food_city and food_city.lower() != "unknown":
            destination_city = food_city
        
        result_state = {
            **state,
            "food_city": food_city or None,
            "cuisine": cuisine or None,
            "destination_city": destination_city,  # ← ADD THIS: share with other workflows
            "food_missing": True,
            "missing": False,              # clear flight's missing flag
            "final_reply": followup,       # UI shows Gemini's question
            "awaiting_followup": True,     # latch ON
            "pending_intent": "food",
            "intent": "food",
        }
        print(f"  → Result state food_missing: {result_state.get('food_missing')}")
        print(f"  → Result state final_reply: {result_state.get('final_reply')}")
        print(f"  → Result state pending_intent: {result_state.get('pending_intent')}")
        print(f"  → Result state keys: {list(result_state.keys())}")
        return result_state

    # Required fields present → end this turn with Gemini's confirmation line
    print(f"  → Setting food_missing=False, going to food fetcher")
    confirm = followup or "Got it! Let me find some places to eat."
    
    # Extract destination city from food_city if it's not "unknown"
    destination_city = None
    if food_city and food_city.lower() != "unknown":
        destination_city = food_city
    
    result_state = {
        **state,
        "food_city": food_city,
        "cuisine": cuisine,
        "destination_city": destination_city,  # ← ADD THIS: share with other workflows
        "food_missing": False,
        "missing": False,                 # ensure flight latch is off
        "awaiting_followup": False,       # latch OFF
        "final_reply": confirm,
        "followup": "",                   # avoid reusing old follow-up
        "pending_intent": "food",
        "intent": "food",
    }
    print(f"  → Result state food_missing: {result_state.get('food_missing')}")
    print(f"  → Result state final_reply: {result_state.get('final_reply')}")
    return result_state
