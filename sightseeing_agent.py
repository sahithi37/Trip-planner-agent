from .gemini_utils import get_gemini_model
from .gemini_wrapper import extract_flight_details
from serpapi import GoogleSearch
from datetime import datetime
import os
import json

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

SERPAPI_KEY = os.getenv("SERPAPI_KEY")
if not SERPAPI_KEY:
    raise ValueError("SERPAPI_KEY not found in environment variables")

# Get shared Gemini model instance
model = get_gemini_model()

def run_sightseeing_agent(user_input, chat_history=""):
    """
    Combines Gemini & SerpAPI to give a complete sightseeing plan.
    """
    today = datetime.now().strftime("%B %d, %Y")

    # Step 1: Extract destination using Gemini directly (lightweight)
    destination_prompt = f"""
    You are an intelligent assistant. From the following travel-related sentence, extract the city or country the user wants to visit. 
    Only return the name of the city or place. If unclear, just say "unknown".

    User input: "{user_input}"
    """

    destination = model.generate_content(destination_prompt).text.strip()

    if destination.lower() == "unknown":
        return "❌ I couldn't identify the destination. Could you please clarify the city or place you're interested in?"

    # Step 2: Fetch top sightseeing places from SerpAPI
    try:
        params = {
            "engine": "google",
            "q": f"top tourist attractions in {destination}",
            "api_key": SERPAPI_KEY
        }
        search = GoogleSearch(params)
        results = search.get_dict()

        serp_attractions = []
        for item in results.get("organic_results", []):
            title = item.get("title")
            snippet = item.get("snippet")
            link = item.get("link")
            if title and snippet and link:
                serp_attractions.append(f"🔗 [{title}]({link}) — {snippet}")
    except Exception as e:
        serp_attractions = []

    serp_section = "\n".join(serp_attractions[:5]) if serp_attractions else "No real-time attractions found."

    # Step 3: Prompt Gemini for full research + embed real-time places
    prompt = f"""
You are a highly knowledgeable travel research assistant. Today is {today}.

The user is planning to visit **{destination}**.

Follow these exact instructions:

1. Identify the travel destination specified by the user.
2. Gather detailed information on the destination, including climate, culture, and safety tips.
3. Find popular attractions, landmarks, and must-visit places.
4. Search for activities that match the user’s interests and travel style (e.g., solo, family, food, nature).
5. Prioritize information from reliable sources and official travel guides (like Lonely Planet, TripAdvisor, etc.).
6. Provide a well-structured summary with key insights and recommendations.

Use this real-time list of attractions from Google in your 🗺️ Must-See Places section:
{serp_section}

Structure your response in this format:

### 🌍 Introduction
Briefly describe the destination and why it's popular.

### ☀️ Weather & Safety
Talk about the typical climate and any safety tips for travelers.

### 🗺️ Must-See Places
Use the list above. Add insights if necessary.

### 🎯 Activities & Experiences
Suggest things to do depending on travel style (solo, couples, family, nature, etc).

### 💡 Bonus Tips
Offer any local insights, cultural etiquette, or money-saving advice.

User's query: "{user_input}"

Chat history: {chat_history}
"""

    # at the end of run_sightseeing_agent
    reply = model.generate_content(prompt).text.strip()
    return {"reply": reply, "destination": destination}

if __name__ == "__main__":
    user_query = "What are some good places to visit in Rome?"
    result = run_sightseeing_agent(user_query)

    print("\n🧳 Travel Assistant Says:\n")
    print(result)
