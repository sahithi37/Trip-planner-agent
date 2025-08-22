from .gemini_utils import get_gemini_model
from datetime import datetime
import json
from typing import Dict, List, Optional
import re

# Get shared Gemini model instance
model = get_gemini_model()

def run_itinerary_agent(user_input: str, chat_history: str = "") -> Dict:
    """
    Main itinerary agent function that generates personalized itineraries.
    Since this is called from the itinerary workflow, we know the user wants trip planning.
    """
    today = datetime.now().strftime("%B %d, %Y")
    
    # Extract trip details using Gemini
    details_prompt = f"""
Extract trip planning details from this user request: "{user_input}"

Return a JSON object with:
{{
  "destination": "city/country name",
  "duration": "number of days/weeks",
  "travelers": "number of people",
  "budget": "budget/moderate/luxury",
  "interests": ["culture", "food", "nature", "shopping", "adventure"]
}}

Only return the JSON, no other text.
"""
    
    try:
        details_response = model.generate_content(details_prompt).text.strip()
        if "{" in details_response and "}" in details_response:
            json_start = details_response.index("{")
            json_str = details_response[json_start:details_response.rindex("}")+1]
            trip_details = json.loads(json_str)
        else:
            trip_details = {"destination": "unknown", "duration": "7 days", "travelers": 1, "budget": "moderate", "interests": []}
    except:
        trip_details = {"destination": "unknown", "duration": "7 days", "travelers": 1, "budget": "moderate", "interests": []}
    
    # Generate detailed itinerary using Gemini
    itinerary_prompt = f"""
You are an expert travel planner. Create a detailed day-by-day itinerary for a trip to {trip_details.get('destination', 'an amazing destination')}.

Trip Details:
- Destination: {trip_details.get('destination', 'Unknown')}
- Duration: {trip_details.get('duration', '7 days')}
- Travelers: {trip_details.get('travelers', 1)} person(s)
- Budget: {trip_details.get('budget', 'moderate')}
- Interests: {', '.join(trip_details.get('interests', []))}
- Today's date: {today}

Create a detailed itinerary with:
1. Trip overview and highlights
2. Day-by-day schedule with morning, afternoon, and evening activities
3. Specific attractions, restaurants, and experiences
4. Transportation recommendations
5. Accommodation suggestions
6. Estimated costs
7. Local tips and cultural insights

Make it engaging, practical, and personalized to their interests and budget.
Structure it with clear sections and emojis for readability.
"""

    itinerary = model.generate_content(itinerary_prompt).text.strip()
    
    return {
        "reply": itinerary,
        "destination": trip_details.get("destination"),
        "intent": "itinerary"
    }

# Test function
if __name__ == "__main__":
    # Test the itinerary agent
    test_inputs = [
        "I want to plan a complete trip to Japan for 10 days",
        "Help me plan a vacation to Paris for a week",
        "Create an itinerary for Italy for 2 weeks with my family"
    ]
    
    for i, user_input in enumerate(test_inputs, 1):
        print(f"\n📝 Test {i}: '{user_input}'")
        print("-" * 50)
        
        result = run_itinerary_agent(user_input)
        print(f"Intent: {result['intent']}")
        print(f"Destination: {result['destination']}")
        print(f"Reply: {result['reply'][:200]}...")
        print("=" * 50)
