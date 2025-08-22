import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from tools.itinerary_agent import run_itinerary_agent

def itinerary_node(state: dict) -> dict:
    """
    LangGraph node for handling complete trip planning and itinerary generation.
    
    This node:
    - Uses the existing itinerary_agent for trip planning
    - Maintains conversation context and chat history
    - Handles both new trip requests and modifications
    - Provides proper error handling and fallbacks
    - Updates state for downstream workflows
    """
    try:
        # Extract input data from state
        user_input = state.get("user_input", "")
        chat_history = state.get("chat_history", "")
        
        # 🚨 CRITICAL FIX: Preserve context from previous workflows
        existing_destination = state.get("destination_city")
        existing_departure_date = state.get("departure_date")
        existing_return_date = state.get("return_date")
        existing_trip_type = state.get("trip_type")
        existing_travel_group = state.get("travel_group")
        
        print("🎯 ITINERARY NODE EXECUTED!")
        print(f"  User Input: '{user_input}'")
        print(f"  Chat History: '{chat_history}'")
        print(f"  🚨 Context Preservation:")
        print(f"    Existing Destination: {existing_destination}")
        print(f"    Existing Dates: {existing_departure_date} to {existing_return_date}")
        print(f"    Existing Trip Type: {existing_trip_type}")
        print(f"    Existing Travel Group: {existing_travel_group}")
        
        # 🚨 CRITICAL FIX: Build context-aware prompt
        context_enhanced_input = user_input
        if existing_destination:
            context_enhanced_input = f"Context: I'm planning a trip to {existing_destination}. {user_input}"
            if existing_departure_date and existing_return_date:
                context_enhanced_input += f" Travel dates: {existing_departure_date} to {existing_return_date}"
            if existing_trip_type:
                context_enhanced_input += f" Trip type: {existing_trip_type}"
            if existing_travel_group:
                context_enhanced_input += f" Travel group: {existing_travel_group}"
        
        print(f"  🚨 Enhanced Input: '{context_enhanced_input}'")
        
        # Run the itinerary agent with enhanced context
        result = run_itinerary_agent(context_enhanced_input, chat_history)
        print(f"  Itinerary Agent Result: {result}")
        
        # Extract response data with fallbacks
        final_reply = result.get("reply", "I'm sorry, I couldn't generate an itinerary. Please try again.")
        intent = result.get("intent", "general")
        destination = result.get("destination")
        
        print(f"  Final Reply: {final_reply}")
        print(f"  Intent: {intent}")
        print(f"  Destination: {destination}")
        
        # Update chat history
        updated_chat_history = chat_history + f"\nUser: {user_input}\nAssistant: {final_reply}"
        
        # Return updated state with context preservation
        return {
            "final_reply": final_reply,
            "intent": intent,
            # 🚨 CRITICAL FIX: Preserve existing context if no new destination specified
            "destination_city": destination or existing_destination,
            "departure_date": existing_departure_date,
            "return_date": existing_return_date,
            "trip_type": existing_trip_type,
            "travel_group": existing_travel_group,
            "awaiting_followup": False,
            "chat_history": updated_chat_history,
            "missing": False,  # Clear any missing flags from other workflows
            "pending_intent": intent,  # Set current intent for routing
            # Clear food-specific flags if switching from food workflow
            "food_missing": False,
            "food_city": None,
            "cuisine": None
        }
        
    except Exception as e:
        print(f"❌ Error in itinerary_node: {e}")
        
        # Return error state with fallback response
        error_reply = f"I'm sorry, I encountered an error while planning your trip: {str(e)}. Please try again or ask for a different service."
        
        return {
            "final_reply": error_reply,
            "intent": "error",
            "destination_city": None,
            "awaiting_followup": False,
            "chat_history": chat_history + f"\nUser: {user_input}\nAssistant: {error_reply}",
            "missing": False,
            "pending_intent": "error",
            "food_missing": False
        }


# Test function for development
if __name__ == "__main__":
    test_input = {
        "user_input": "Plan a complete trip to Paris for 5 days",
        "chat_history": ""
    }
    
    result = itinerary_node(test_input)
    print("\n🧪 Itinerary Node Test Output:")
    print(f"Final Reply: {result.get('final_reply', 'No reply')}")
    print(f"Intent: {result.get('intent', 'No intent')}")
    print(f"Destination: {result.get('destination_city', 'No destination')}")
