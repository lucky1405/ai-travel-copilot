import streamlit as st
import requests
import json
import uuid
import os

# --- CONFIG ---
# FASTAPI_STREAM_URL = "http://127.0.0.1:8000/api/chat/stream"
# FASTAPI_RESUME_URL = "http://127.0.0.1:8000/api/chat/resume"

BACKEND_BASE_URL = os.getenv("BACKEND_URL", "https://ai-travel-copilot-61xv.onrender.com")
FASTAPI_STREAM_URL = f"{BACKEND_BASE_URL}/api/chat/stream"
FASTAPI_RESUME_URL = f"{BACKEND_BASE_URL}/api/chat/resume"

st.set_page_config(page_title="AI Travel Copilot", page_icon="✈️", layout="wide")

# --- UI HEADER ---
st.title("✈️ AI Travel Copilot")
st.markdown("An autonomous LangGraph agent featuring **SQLite persistence**, **live API tooling**, and **financial guardrails**.")
st.divider()

# --- SESSION STATE INITIALIZATION ---
if "thread_id" not in st.session_state:
    st.session_state.thread_id = "streamlit_session_" + str(uuid.uuid4())[:8]
if "messages" not in st.session_state:
    st.session_state.messages = []
if "awaiting_approval" not in st.session_state:
    st.session_state.awaiting_approval = False

# --- SIDEBAR CONFIGURATION ---
with st.sidebar:
    st.header(" Trip Settings")
    
    # Dynamic Budget Slider!
    user_budget = st.slider(
        "Maximum Budget (INR) 💰", 
        min_value=5000, 
        max_value=100000, 
        value=20000, 
        step=1000,
        help="The agent will audit live flight and hotel prices against this ceiling."
    )
    
    st.divider()
    st.info(f" **Active Thread ID:**\n`{st.session_state.thread_id}`\n\n*This maintains your memory state in the SQLite database.*")
    
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.session_state.thread_id = "streamlit_session_" + str(uuid.uuid4())[:8]
        st.session_state.awaiting_approval = False
        st.rerun()

# --- DISPLAY CHAT HISTORY ---
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# --- CORE STREAMING LOGIC ---
def process_sse_stream(url: str, payload: dict, is_resume: bool = False):
    with st.chat_message("assistant"):
        status_placeholder = st.empty()
        log_placeholder = st.expander("🛠️ Graph Execution Logs (ReAct Node Flow)", expanded=not is_resume)
        final_output_placeholder = st.empty()

        if is_resume:
            status_placeholder.info(" Approval received! Generating final itinerary...")
        else:
            status_placeholder.info(" Initializing LangGraph workflow...")

        log_stream_content = ""
        final_itinerary_text = ""

        try:
            with requests.post(url, json=payload, stream=True) as response:
                if response.status_code != 200:
                    status_placeholder.error(f"Server error: {response.status_code}")
                    st.stop()

                for line in response.iter_lines():
                    if not line:
                        continue

                    decoded_line = line.decode('utf-8')
                    if decoded_line.startswith("data: "):
                        json_str = decoded_line[6:]

                        try:
                            event_data = json.loads(json_str)
                            event_type = event_data.get("event")

                            if event_type == "node_completion":
                                node_name = event_data.get("node", "unknown")
                                full_content = event_data.get("full_text") or event_data.get("message_preview") or ""

                                log_stream_content += f"**Node Completed:** `{node_name}`\n"
                                log_placeholder.markdown(log_stream_content)
                                status_placeholder.info(f" Processing in node: `{node_name}`...")

                                if (node_name == "itinerary" or node_name == "generate_itinerary") and full_content:
                                    final_itinerary_text = full_content
                                    final_output_placeholder.markdown(final_itinerary_text)

                            elif event_type == "hitl_paused":
                                st.session_state.awaiting_approval = True
                                status_placeholder.warning("⏸️ System Paused for Human Approval!")

                            # Catches explicit error events sent from FastAPI backend
                            elif event_type == "error":
                                status_placeholder.error(f" Backend Graph Error: {event_data.get('message')}")
                                st.stop()

                        except json.JSONDecodeError:
                            pass

            if final_itinerary_text:
                st.session_state.messages.append({"role": "assistant", "content": final_itinerary_text})
            elif log_stream_content and not st.session_state.awaiting_approval:
                st.session_state.messages.append({"role": "assistant", "content": "Itinerary compiled successfully. Please check logs or refresh."})

            if not st.session_state.awaiting_approval:
                status_placeholder.success(" Processing complete!")

            st.rerun()

        except Exception as e:
            status_placeholder.error(f"Could not connect to FastAPI server. Details: {e}")

# --- HANDLE HUMAN-IN-THE-LOOP INTERRUPT INTERFACE ---
if st.session_state.awaiting_approval:
    st.warning("⏸️ **Graph Paused:** The agent has collected flight and hotel data, but needs your approval before rendering the final itinerary.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button(" Approve & Generate Itinerary", use_container_width=True):
            st.session_state.awaiting_approval = False
            payload = {"thread_id": st.session_state.thread_id, "action": "approve"}
            process_sse_stream(FASTAPI_RESUME_URL, payload, is_resume=True)
    with col2:
        if st.button(" Reject / Cancel", use_container_width=True):
            st.session_state.awaiting_approval = False
            payload = {"thread_id": st.session_state.thread_id, "action": "reject"}
            requests.post(FASTAPI_RESUME_URL, json=payload)
            st.rerun()

# --- CHAT INPUT ---
if prompt := st.chat_input("Plan a 3-day weekend trip to Goa..."):
    if st.session_state.awaiting_approval:
        st.error("Please act on the pending approval request before sending a new prompt.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # dynamically inject the slider's budget into the payload!
    payload = {
        "query": prompt, 
        "thread_id": st.session_state.thread_id, 
        "max_budget_inr": user_budget 
    }
    process_sse_stream(FASTAPI_STREAM_URL, payload)