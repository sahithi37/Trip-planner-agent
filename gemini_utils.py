#!/usr/bin/env python3
"""
Shared Gemini utilities for all travel assistant modules.
Provides a common model instance and configuration.
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables
load_dotenv()

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GOOGLE_API_KEY not found in environment variables")

genai.configure(api_key=GEMINI_API_KEY)

# Create shared model instance
model = genai.GenerativeModel("gemini-2.0-flash")

def get_gemini_model():
    """Get the shared Gemini model instance."""
    return model

def detect_intent(user_input):
    """
    Detects user intent using Gemini.
    """
    prompt = f"""
You are a travel assistant. Classify the user's intent into one of these categories:
- "itinerary": if the user wants complete trip planning, day-by-day schedules, or full vacation planning
- "flight": if the user wants to search, book, or check flights
- "sightseeing": if the user wants to explore places, attractions, or tourist spots in a location
- "hotel": if the user wants to book, search, or find hotels or accommodations
- "food": restaurants, dining, cafes, local food, cuisines, places to eat

Only respond with one word: itinerary, flight, sightseeing, hotel, or food.

User query: "{user_input}"
"""
    response = model.generate_content(prompt)
    return response.text.strip().lower()
