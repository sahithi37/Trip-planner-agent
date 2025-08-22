from tools.gemini_utils import get_gemini_model

# Get shared model instance
model = get_gemini_model()
def extract_flight_details(user_input, conversation_state=None):
    """
    Extracts flight booking info, including IATA codes, and responds with a JSON block + a natural follow-up if needed.
    """
    prompt = f"""
You are a helpful travel assistant. Extract the user's flight booking details and identify any missing information.

---

### TASK

1. Extract the following:
  - departure_city
  - destination_city
  - departure_date
  - return_date (if round trip)
  - trip_type (one-way or round-trip)
  - travel_group (solo, family, friends)
If the destination is a country (e.g."US", "Japan"), assume the default city is the capital or main travel hub (e.g."washington DC", "Tokyo").
And if they mention any state use the main city in that state (e.g. "California" → "Los Angeles", "Texas" → "Houston").

2. Also include **IATA codes** if you know the cities and don't hallucinate if you don't:
  - iata_from (for departure_city)
  - iata_to (for destination_city)

3. **IMPORTANT**: Check the conversation context carefully. If the user previously mentioned a destination (like "restaurants in Korea" or "food in Paris"), use that as the destination_city unless they specify a different one.

4. **DATE HANDLING**: 
   - Convert date formats like "aug 20", "august 20", "20 aug" to "2025-08-20"
   - If user says "returning on aug 30", extract return_date as "2025-08-30"
   - If user says "departing on aug 20", extract departure_date as "2025-08-20"
   - Always use YYYY-MM-DD format for dates

5. **CONTEXT AWARENESS**: 
   - If the user has already provided information in previous messages, don't ask for it again
   - Pay attention to phrases like "I will be departing from...", "returning on...", "traveling with..."

---

### FORMAT

Always respond in this format after receiving all the required fields and don't include any other text:

{{
  "departure_city": "...",
  "destination_city": "...",
  "departure_date": "...",
  "return_date": "...",
  "trip_type": "...",
  "travel_group": "...",
  "iata_from": "...",
  "iata_to": "..."
}}

On the next line, write a friendly follow-up question for any missing field.  
If all fields are complete, reply:
"Got it! Let me find some flights for you."

---

### EXAMPLES

User: "I want to fly to Paris with my family"
Response:
{{
  "departure_city": null,
  "destination_city": "Paris",
  "return_date": null,
  "trip_type": null,
  "travel_group": "family",
  "iata_from": null,
  "iata_to": "CDG"
}}
May I know your departure city and the travel dates?

User: "Book a one-way trip from Delhi to New York on August 15"
Response:
{{
  "departure_city": "Delhi",
  "destination_city": "New York",
  "departure_date": "2025-08-15",
  "return_date": null,
  "trip_type": "one-way",
  "travel_group": null,
  "iata_from": "DEL",
  "iata_to": "JFK"
}}
Are you traveling solo, with family, or with friends?

User: "yeah i will be departing from newyork on aug 20 with friends and it is a round trip"
Response:
{{
  "departure_city": "New York",
  "destination_city": null,
  "departure_date": "2025-08-20",
  "return_date": null,
  "trip_type": "round-trip",
  "travel_group": "friends",
  "iata_from": "JFK",
  "iata_to": null
}}
What is your destination and return date?

User: "returning on aug 30"
Response:
{{
  "departure_city": "New York",
  "destination_city": null,
  "departure_date": "2025-08-20",
  "return_date": "2025-08-30",
  "trip_type": "round-trip",
  "travel_group": "friends",
  "iata_from": "JFK",
  "iata_to": null
}}
What is your destination city?

---

Now handle this user:
"{user_input}"

Previous context: {conversation_state}
"""
    response = model.generate_content(prompt)
    return response.text.strip()



