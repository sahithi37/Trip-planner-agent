import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from tools.gemini_utils import get_gemini_model
from serpapi import GoogleSearch
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
if not SERPAPI_KEY:
    raise ValueError("SERPAPI_KEY not found in environment variables")

# Get shared Gemini model instance
model = get_gemini_model()

def run_hotel_agent(user_input, chat_history=""):
    today = datetime.now().strftime("%B %d, %Y")

    # Step 1: Use Gemini to extract location
    extract_location_prompt = f"""
You are an AI assistant. From the following user query, extract the city or destination they want to find hotels in. 
Only return the name of the place. If unclear, just return "unknown".

User query: "{user_input}"
"""
    location = (model.generate_content(extract_location_prompt).text or "").strip()

    if not location or location.lower() == "unknown":
        return {
            "reply": "❌ I couldn't determine the location to find hotels. Please clarify the city or destination.",
            "destination": None
        }

    # Step 2: Search for hotels via SerpAPI
    try:
        params = {
            "engine": "google_hotels",
            "q": f"best hotels in {location}",
            "api_key": SERPAPI_KEY
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        hotels = []
        for item in results.get("organic_results", []):
            title = item.get("title")
            snippet = item.get("snippet")
            link = item.get("link")
            if title and snippet and link:
                hotels.append(f"🏨 [{title}]({link}) — {snippet}")
    except Exception:
        hotels = []

    hotel_section = "\n".join(hotels[:5]) if hotels else "No hotel listings found in real-time."

    # Step 3: Generate final response using Gemini
    response_prompt = f"""
You are a helpful hotel booking assistant. Today is {today}.

The user is searching for hotels in **{location}**.

Here are real-time results:
{hotel_section}

Structure your response like this:

### 🏨 Recommended Hotels in {location}
        "Identify key locations in the user's travel itinerary.",
        "Search for highly rated hotels near those locations.",
        "Search for top-rated restaurants based on cuisine preferences and proximity.",
        "Prioritize results based on user preferences, ratings, and availability.",
        "Provide direct booking links or reservation options where possible."

### 📌 Booking Tips
Mention how to find deals, whether to book early, any known hotel zones in the area, etc.

User input: "{user_input}"
Chat history: "{chat_history}"
"""
    reply = (model.generate_content(response_prompt).text or "").strip()

    return {
        "reply": reply,
        "destination": location
    }


# CLI Test
if __name__ == "__main__":
    test_input = "Can you find me good hotels in Bangkok?"
    out = run_hotel_agent(test_input)
    print("\n🛏️ Hotel Assistant:\n")
    print(out["reply"])
    print("\n[debug] destination parsed:", out.get("destination"))
