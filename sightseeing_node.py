import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from tools.sightseeing_agent import run_sightseeing_agent

def sightseeing_node(state):
    user_input   = state.get("user_input", "") or ""
    chat_history = state.get("chat_history", "")
    flight_data  = state.get("flight_data") or {}

    # ✅ Always use stored destination first
    dest = state.get("destination_city") or flight_data.get("destination_city")
    print("destination:",dest)
    print("📌 FORMAT sets dest | root:", state.get("destination_city"),
      "| flight_data:", state.get("flight_data", {}).get("destination_city"))

    # If we still don't have a destination, run the agent with original input
    if not dest:
        try:
            out = run_sightseeing_agent(user_input, chat_history)
            if isinstance(out, dict):
                state["final_reply"] = out.get("reply", "")
                state["destination_city"] = out.get("destination")
            else:
                state["final_reply"] = out
            state["missing"] = False
            return state
        except Exception as e:
            state["final_reply"] = f"❌ Sightseeing agent failed: {str(e)}"
            state["missing"] = False
            return state

    # ✅ Enrich input with known destination if it's not mentioned
    enriched_input = user_input
    if dest.lower() not in user_input.lower():
        enriched_input = f"{user_input} in {dest}"

    try:
        out = run_sightseeing_agent(enriched_input, chat_history)
        if isinstance(out, dict):
            state["final_reply"] = out.get("reply", "")
            state["destination_city"] = out.get("destination") or dest
        else:
            state["final_reply"] = out
        state["missing"] = False
        return state
    except Exception as e:
        state["final_reply"] = f"❌ Sightseeing agent failed: {str(e)}"
        state["missing"] = False
        return state


if __name__ == "__main__":
    test_input = {
        "user_input": "I want to explore Rome and see the most famous places",
        "chat_history": ""
    }
    result = sightseeing_node(test_input)
    print("\n🧪 Sightseeing Node Test Output:")
    print(result)
