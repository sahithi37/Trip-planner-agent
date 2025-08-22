import langgraph
from langgraph.graph import StateGraph, END
from typing import TypedDict

# Import LangGraph nodes
from nodes.gemini_extractor import gemini_extractor_node
from nodes.missing_field_checker import missing_field_checker_node
from nodes.iata_resolver import iata_resolver_node, retry_with_nearby_airport_node
from nodes.flight_fetch import flight_fetcher_node
from nodes.response_formatter import response_formatter_node
from nodes.sightseeing_node import sightseeing_node  # ✅ New node
from tools.gemini_utils import detect_intent, get_gemini_model 
from nodes.hotel_node import hotel_agent 
from nodes.food_extractor import gemini_food_extractor_node
from nodes.food_missing_checker import food_missing_checker_node
from tools.food_fetcher import food_fetcher_node  # Import food fetcher node
# Import the itinerary node (consistent with other agent imports)
from nodes.itinerary_node import itinerary_node
from typing import Annotated, List

# Get shared Gemini model instance
model = get_gemini_model()

class TravelState(TypedDict, total=False):
    user_input: str
    chat_history: str
    gemini_reply: str
    followup: str
    missing: bool
    flight_data: dict

    # NEW shared fields
    destination_city: str
    departure_date: str
    return_date: str
    trip_type: str
    travel_group: str
    iata_from: str
    iata_to: str

    flights: list
    final_reply: str
    retry_attempted: bool
    awaiting_followup: bool  # ← add this
    
    # Intent tracking fields
    pending_intent: str      # ← ADD THIS: tracks which workflow to continue
    intent: str              # ← ADD THIS: current detected intent
    
     # Food-specific (all optional)
    food_city: str           # defaults to destination_city if missing
    cuisine: str             # e.g., "Kuwaiti", "Indian", "seafood", "vegan"
    dietary: str             # e.g., "vegetarian", "halal", "gluten-free"
    price_level: str         # $, $$, $$$ (or cheap/moderate/expensive)
    meal_time: str           # breakfast / lunch / dinner / late-night
    party_size: int
    food_missing: bool       # ← ADD THIS: tracks if food workflow needs more info


# 2. Create graph builder
builder = StateGraph(state_schema=TravelState)
def debug_node(name, func):
    def wrapper(state):
        print(f"\n🔍 State before {name}:")
        for k, v in state.items():
            print(f"  {k}: {v}")

        result = func(state)

        print(f"\n✅ State after {name}:")
        for k, v in result.items():
            print(f"  {k}: {v}")

        return result
    return wrapper





# 4. Define the route_by_intent function as a node
# Define the route_by_intent function as a node
# def route_by_intent_node(state):
#     # Detect user intent from input
#     intent = detect_intent(state["user_input"])
#     print("🧭 Detected Intent:", intent)

#     # Decide the next node based on intent and return it in a dictionary format
#     if intent == "sightseeing":
#         return {"next_node": "sightseeing"}  # Return the next node as part of the state
#     elif intent == "hotel":
#         return {"next_node": "hotel"}  # Return hotel node if intent is "hotel"
#     else:
#         return {"next_node": "flight"}  # Default to "flight" if no match

def route_by_intent_node(state):
    print(f"\n🔍 Route by Intent Node Debug:")
    print(f"  User Input: '{state.get('user_input', '')}'")
    print(f"  Awaiting Followup: {state.get('awaiting_followup')}")
    print(f"  Pending Intent: {state.get('pending_intent')}")
    print(f"  Intent: {state.get('intent')}")
    print(f"  Food Missing: {state.get('food_missing')}")
    print(f"  Missing: {state.get('missing')}")
    
    # 🔍 Use Gemini's intent detection for efficient routing
    text = state.get("user_input", "")
    detected_intent = detect_intent(text)
    print(f"  🧭 Gemini detected intent: {detected_intent}")
    
    # If this is a new intent (different from current), update the state
    current_intent = state.get("intent", "").lower()
    if detected_intent and detected_intent != current_intent:
        print(f"  🔄 Intent change detected: {current_intent} → {detected_intent}")
        return {
            "next_node": detected_intent,
            "intent": detected_intent,
            "pending_intent": detected_intent
        }
    
    print(f"  ✅ Using current intent: {current_intent}")
    
    # ⛓️ Follow-up latch: use intent detection for continuation
    if state.get("awaiting_followup"):
        current_intent = state.get("intent", "").lower()
        
        # Use Gemini to detect if this is a continuation of the current workflow
        continuation_prompt = f"""
You are a travel assistant. The user is in the middle of a {current_intent} workflow and has provided additional information.

Current workflow: {current_intent}
User's latest input: "{state.get('user_input', '')}"

Determine if this input is:
1. A continuation of the current {current_intent} workflow (user providing missing details)
2. A request to switch to a different workflow

Respond with only one word:
- "continue" if this continues the {current_intent} workflow
- "switch" if this requests a different workflow
"""
        
        try:
            continuation_response = model.generate_content(continuation_prompt).text.strip().lower()
            print(f"  🔍 Continuation detection: {continuation_response}")
            
            if continuation_response == "continue":
                print(f"  🚁 {current_intent} workflow continuation detected")
                # Route to the appropriate node based on current intent
                node_mapping = {
                    "food": "food",
                    "flight": "flight",
                    "hotel": "hotel",
                    "sightseeing": "sightseeing",
                    "itinerary": "itinerary",
                }
                next_node = node_mapping.get(current_intent, "flight")
                print(f"  Next Node: {next_node}")
                return {"next_node": next_node}
            else:
                print(f"  🔄 Workflow switch detected, will use intent detection")
        except Exception as e:
            print(f"  ⚠️ Continuation detection failed: {e}, falling back to intent detection")
        
        # If continuation detection fails or suggests switching, fall back to intent detection
        print(f"  📍 Using intent detection for routing")

    # Normal routing on latest message only
    text = state.get("user_input", "")
    intent = detect_intent(text)
    print(f"  🧭 Detected Intent: {intent}")
    
    # Map the detected intent to the correct node
    intent_to_node = {
        "itinerary": "itinerary",
        "flight": "flight",      # This maps to the flight workflow
        "sightseeing": "sightseeing",
        "hotel": "hotel",
        "food": "food"
    }
    
    next_node = intent_to_node.get(intent, "flight")
    print(f"  Next Node: {next_node}")
    print(f"  🚀 Returning state with next_node: {next_node}")
    return {"next_node": next_node, "intent": intent}

# mapping must include food_extract
builder.add_conditional_edges(
    "route_by_intent",
    lambda s: s["next_node"],
    {"sightseeing":"sightseeing","hotel":"hotel","flight":"flight","food":"food","itinerary":"itinerary"}
)



# Register the node with the builder
builder.add_node("route_by_intent", route_by_intent_node)

# 3. Register all nodes
builder.add_node("flight", gemini_extractor_node)
builder.add_node("check", missing_field_checker_node)



builder.add_node("itinerary", itinerary_node)
builder.add_node("iata", iata_resolver_node)
builder.add_node("fetch", flight_fetcher_node)
builder.add_node("retry", retry_with_nearby_airport_node)
builder.add_node("format", response_formatter_node)
builder.add_node("sightseeing", sightseeing_node)
builder.add_node("hotel", hotel_agent)
builder.add_node("food", gemini_food_extractor_node)
builder.add_node("food_check", food_missing_checker_node)
builder.add_node("food_fetch", food_fetcher_node)  # Add food fetcher node


# 5. Set entry point to the route_by_intent node directly (no need for router)
builder.set_entry_point("route_by_intent")



# 7. Flight workflow static edges
builder.add_edge("flight", "check")
builder.add_edge("iata", "fetch")
builder.add_edge("retry", "fetch")
builder.add_edge("format", END)

# 8. Sightseeing ends the workflow
builder.add_edge("sightseeing", END)
builder.add_edge("hotel", END)  # ✅ NEW EDGE FOR HOTEL NODE
builder.add_edge("itinerary", END)  # ✅ NEW EDGE FOR ITINERARY NODE
builder.add_edge("food", "food_check")

def food_should_continue(state):
    return "ask" if state.get("food_missing") else "fetch"

# Food workflow: ask → question, fetch → get restaurants
builder.add_conditional_edges("food_check", food_should_continue, {
    "ask": END,
    "fetch": "food_fetch"
})

# Food fetcher ends the workflow after providing recommendations
builder.add_edge("food_fetch", END)


def should_continue(state):
    # If the checker marked fields as missing, pause the graph so UI can show the follow-up
    if state.get("missing"):
        return "ask"
    return "go"

builder.add_conditional_edges("check", should_continue, {
    "ask": END,   # ← END the turn to display final_reply
    "go": "iata"
})

# 10. Conditional retry logic from `fetch`
def retry_if_no_flights(state):
    if not state.get("flights") and not state.get("retry_attempted", False):
        return "retry"
    return "format"

builder.add_conditional_edges("fetch", retry_if_no_flights, {
    "retry": "retry",
    "format": "format"
})

# for node_name, node_func in list(builder.nodes.items()):
#     if callable(node_func):
#         builder.nodes[node_name] = debug_node(node_name, node_func)


# 11. Compile the graph
graph = builder.compile()

# 12. Test CLI (only runs when executed directly)
if __name__ == "__main__":
    print("✈️ Starting AI Travel Assistant...\n")

    prev = {}

    def run_turn(user_text: str):
        global prev
        inp = {**prev, "user_input": user_text}
        result = graph.invoke(inp, config={"recursion_limit": 50})
        prev = {**prev, **result}
        print("\n🤖 Final Assistant Reply:\n", result.get("final_reply", "No final reply generated."))
        return result

    # Turn 1: user asks flights
    prev = run_turn("I want to go to Paris, can you fetch some flights for me?")

    # Turn 2: user asks sightseeing (should reuse destination from previous turn)
    prev = run_turn("What should I explore there?")

    # Turn 3: user asks hotels (still reuses destination)
    prev = run_turn("Find good hotels there under $200/night")
