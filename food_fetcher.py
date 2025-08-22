import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from tools.gemini_utils import get_gemini_model
from serpapi import GoogleSearch
from datetime import datetime
import os

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
if not SERPAPI_KEY:
    raise ValueError("SERPAPI_KEY not found in environment variables")

# Get shared Gemini model instance
model = get_gemini_model()

def extract_food_details(user_input, chat_history="", default_city=""):
    """
    Extracts food preferences from user input using Gemini, with smart context switching.
    Returns the raw Gemini response for the food extractor to parse.
    """
    
    # Detect if this is a modification request using Gemini
    modification_prompt = f"""
You are a dining assistant. The user has provided restaurant preferences.

Previous context:
- City: {default_city or 'None'}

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
        # Smart context-aware prompt for modifications
        extract_food_prompt = f"""
You are a dining assistant. The user is MODIFYING their previous restaurant request.

CURRENT CONTEXT:
- Previous city: {default_city or 'None'}
- Previous cuisine: (from chat history)

USER'S MODIFICATION: "{user_input}"

INSTRUCTIONS:
1. ONLY extract the fields that are explicitly changing
2. If the user says "actually, I want Italian instead" → only return {{"cuisine": "Italian"}}
3. If the user says "actually, I want it in Tokyo" → only return {{"food_city": "Tokyo"}}
4. If the user says "actually, I want Italian in Tokyo" → return {{"food_city": "Tokyo", "cuisine": "Italian"}}
5. DO NOT include fields that aren't changing
6. DO NOT set fields to "unknown" unless explicitly stated

EXAMPLES:
- "actually, I want Italian instead" → {{"cuisine": "Italian"}}
- "actually, I want it in Tokyo" → {{"food_city": "Tokyo"}}
- "actually, I want Italian in Tokyo" → {{"food_city": "Tokyo", "cuisine": "Italian"}}
- "ohh no can you recommend some indian cuisine restaurants" → {{"cuisine": "Indian"}}

Return ONLY the JSON object with changed fields:
{{"field": "new_value"}}

On the next line, write a friendly follow-up question for any missing required fields.
If all required fields are complete, reply:
"Got it! Let me find some restaurants for you."

User modification: "{user_input}"
Previous city context: "{default_city}"
"""
    else:
        # Standard prompt for new requests
        extract_food_prompt = f"""
You are a dining assistant. Extract the user's restaurant preferences.

REQUIRED fields:
- food_city  (Extract the city/country mentioned in the request. If user says "restaurants in Korea", food_city should be "Korea". If user says "food there" and default_city "{default_city}" is given, use it. Otherwise "unknown".)
- cuisine    (e.g., Korean, Indian, seafood, cafe). If not stated, return "unknown".

OPTIONAL fields (only fill if the user clearly mentions them; otherwise null):
- dietary     (vegetarian, vegan, halal, gluten-free)
- price_level ($, $$, $$$)
- meal_time   (breakfast, lunch, dinner, late-night)
- party_size  (integer)

IMPORTANT: If the user mentions a country or city for food (like "restaurants in Korea", "food in Paris"), extract that as food_city.

FORMAT:
Return exactly one JSON object with these keys:
{{
  "food_city": "...",
  "cuisine": "...",
  "dietary": ...,
  "price_level": ...,
  "meal_time": ...,
  "party_size": ...
}}

On the next line, write a friendly follow-up question for any missing required fields.
If all required fields are complete, reply:
"Got it! Let me find some restaurants for you."

User query: "{user_input}"
Previous context: {chat_history}
Default city hint: "{default_city}"
"""
    
    gemini_result = (model.generate_content(extract_food_prompt).text or "").strip()
    return gemini_result



def search_restaurants(food_city, cuisine, dietary=None, price_level=None, meal_time=None, party_size=None):
    """
    Search for restaurants using already-extracted food preferences.
    """
    try:
        # Step 1: Search for restaurants via SerpAPI
        params = {
            "engine": "google",
            "q": f"best {cuisine} restaurants in {food_city}",
            "api_key": SERPAPI_KEY
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        restaurants = []
        for item in results.get("organic_results", []):
            title = item.get("title")
            snippet = item.get("snippet")
            link = item.get("link")
            if title and snippet and link:
                restaurants.append(f"🍽️ [{title}]({link}) — {snippet}")
    except Exception as e:
        print(f"❌ Error searching restaurants: {e}")
        restaurants = []

    restaurant_section = "\n".join(restaurants[:5]) if restaurants else "No restaurant listings found in real-time."

    # Step 2: Generate final response using Gemini
    today = datetime.now().strftime("%B %d, %Y")
    response_prompt = f"""
You are a helpful restaurant recommendation assistant. Today is {today}.

The user is searching for **{cuisine}** restaurants in **{food_city}**.

Here are real-time results:
{restaurant_section}

Structure your response like this:

### 🍽️ Recommended {cuisine.title()} Restaurants in {food_city}
List the top restaurants with descriptions, ratings (if available), and booking links.

### 📌 Dining Tips
Suggest best times to visit, reservation advice, and any local specialties to try.

Additional preferences:
- Dietary: {dietary or 'Any'}
- Price level: {price_level or 'Any'}
- Meal time: {meal_time or 'Any'}
- Party size: {party_size or 'Any'}
"""
    reply = (model.generate_content(response_prompt).text or "").strip()

    return {
        "reply": reply,
        "restaurants_found": len(restaurants)
    }


# CLI Test
if __name__ == "__main__":
    test_input = "Find me good Indian restaurants in New York for dinner."
    out = run_food_agent(test_input)
    print("\n🍽️ Food Assistant:\n")
    print(out["reply"])
    print("\n[debug] extracted data:", out.get("food_data"))


def food_fetcher_node(state: dict) -> dict:
    """
    LangGraph node that fetches restaurant recommendations when all required food fields are present.
    """
    try:
        # Get food preferences from state
        food_city = state.get("food_city") or state.get("destination_city")
        cuisine = state.get("cuisine")
        
        if not food_city or not cuisine:
            return {
                **state,
                "final_reply": "❌ Missing required food information. Please specify city and cuisine.",
                "food_missing": True
            }
        
        # Search for restaurants using already-extracted preferences
        result = search_restaurants(
            food_city=food_city,
            cuisine=cuisine,
            dietary=state.get("dietary"),
            price_level=state.get("price_level"),
            meal_time=state.get("meal_time"),
            party_size=state.get("party_size")
        )
        
        return {
            **state,
            "final_reply": result.get("reply", "❌ Failed to fetch restaurant recommendations."),
            "food_missing": False,
            "restaurants_found": result.get("restaurants_found", 0)
        }
        
    except Exception as e:
        print(f"❌ Error in food_fetcher_node: {e}")
        return {
            **state,
            "final_reply": f"❌ Error fetching restaurant recommendations: {str(e)}",
            "food_missing": True
        }
