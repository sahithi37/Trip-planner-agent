import streamlit as st
from main_graph import graph
import traceback

st.set_page_config(page_title="✈️ AI Travel Assistant", layout="centered")
st.title("✈️ AI Travel Assistant")

# ---- Session State Setup ----
if "messages" not in st.session_state:
    st.session_state.messages = []

if "chat_history" not in st.session_state:
    st.session_state.chat_history = ""

if "awaiting_followup" not in st.session_state:
    st.session_state.awaiting_followup = False

if "current_intent" not in st.session_state:
    st.session_state.current_intent = None

if "travel_state" not in st.session_state:
    st.session_state.travel_state = {}  # persist graph state

# ---- Render Chat History ----
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---- Choose prompt label ----
if st.session_state.awaiting_followup:
    prompt_label = "✋ Please answer the assistant's question:"
else:
    prompt_label = "Where would you like to travel?"

# ---- Get user input ----
user_input = st.chat_input(prompt_label)

if user_input:
    # Log user message
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    try:
        # 🔄 Handle followup conversations properly
        if st.session_state.awaiting_followup and st.session_state.current_intent:
            # This is a followup to a previous request - enrich the input with context
            if st.session_state.current_intent == "food":
                # For food followups, include destination context
                destination = st.session_state.travel_state.get("destination_city", "")
                if destination and destination.lower() not in user_input.lower():
                    combined_input = f"{user_input} in {destination}"
                else:
                    combined_input = user_input
            else:
                combined_input = user_input
        else:
            # New request - just use the input as is
            combined_input = user_input

        result = graph.invoke(
            {
                **st.session_state.travel_state,  # keep prior state
                "user_input": combined_input,
                "chat_history": st.session_state.chat_history
            },
            config={"recursion_limit": 50}
        )

        # 🧠 Debug output
        with st.expander("🧠 Full Graph Output"):
            st.json(result)
            
        # 🔍 Debug Intent and Followup
        with st.expander("🔍 Debug Intent & Followup"):
            st.write(f"**Current Intent:** {st.session_state.current_intent}")
            st.write(f"**Awaiting Followup:** {st.session_state.awaiting_followup}")
            st.write(f"**Combined Input:** {combined_input}")
            st.write(f"**Food Missing:** {result.get('food_missing')}")
            st.write(f"**Intent from Result:** {result.get('intent')}")
            st.write(f"**Pending Intent:** {result.get('pending_intent')}")
            st.write(f"**Pending Intent from Travel State:** {st.session_state.travel_state.get('pending_intent')}")
            
        # 🔍 Debug State Preservation
        with st.expander("🔍 Debug State Preservation"):
            st.write("**Travel State BEFORE graph invocation:**")
            st.json(st.session_state.travel_state)
            st.write("**Result from graph:**")
            st.json(result)
            st.write("**Travel State AFTER graph invocation:**")
            st.json({**st.session_state.travel_state, **result})

        # 🧾 Get reply: final or follow-up
        reply = result.get("final_reply") or result.get("followup") or "❌ Something went wrong."

        # Show assistant response
        st.session_state.messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)

        # Update chat history
        st.session_state.chat_history += f"\nUser: {user_input}\nAssistant: {reply}"

        # 🔄 Keep current intent in sync (use pending_intent as fallback)
        # 🔄 Keep current intent in sync
        intent = (result.get("intent") or result.get("pending_intent") or "").lower()
        prev_intent = st.session_state.current_intent

        # Only reset state if this is a completely new conversation flow
        # Don't reset if we're just continuing with the same intent or if we have pending data
        if (intent and prev_intent != intent and 
            intent == "flight" and 
            not st.session_state.awaiting_followup and
            not result.get("missing") and
            not result.get("food_missing")):
            st.session_state.travel_state = {}

        if intent:
            st.session_state.current_intent = intent

        # Save current state for persistence (MERGE instead of OVERWRITE)
        st.session_state.travel_state = {**st.session_state.travel_state, **result}

        # ✅ Follow-up banner / latch (covers flights + food + any node that sets awaiting_followup)
        is_sightseeing = st.session_state.current_intent == "sightseeing" or ("top sights" in reply.lower())
        st.session_state.awaiting_followup = (
            result.get("awaiting_followup", False) or
            result.get("missing", False) or
            result.get("food_missing", False)
        ) and not is_sightseeing

    except Exception as e:
        st.error("❌ An unexpected error occurred.")
        st.text(traceback.format_exc())
