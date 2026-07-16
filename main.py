# main.py
import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage
from graph.workflow import app

load_dotenv()

if __name__ == "__main__":
    user_query = (
        "I want to plan a 4-day trip from Delhi to Goa starting next Friday. "
        "Find me express trains and flights, compare them, and build a complete day-by-day vacation plan."
    )
    
    print("="*70)
    print(f"USER QUERY: {user_query}")
    print("="*70)
    
    # 1. Define a unique Thread ID for persistent checkpointing
    thread_config = {"configurable": {"thread_id": "goa_vacation_thread_001"}}
    
    initial_state = {
        "messages": [HumanMessage(content=user_query)],
        "final_itinerary": None
    }
    
    # 2. Run Phase 1: Execution will run until it hits the 'itinerary' interrupt point
    print("\n▶️  [PHASE 1] Starting execution until Checkpoint Interrupt...")
    for event in app.stream(initial_state, config=thread_config):
        for node_name, state_update in event.items():
            print(f"✅ Completed Graph Node: [{node_name}]")
            
    # 3. Inspect Current State at the Checkpoint
    current_state = app.get_state(thread_config)
    print("\n" + "="*70)
    print("⏸️  [GRAPH PAUSED] HITL Checkpoint Reached Before 'itinerary' Node")
    print("="*70)
    print(f"Next Scheduled Node to Execute: {current_state.next}")
    print("Gathered Transport Context Ready for Review:")
    print(current_state.values["messages"][-1].content)
    print("="*70)
    
    # 4. Human-in-the-Loop Interaction (In production, this would be an API response from your frontend)
    input("\n👤 [HUMAN APPROVAL REQUIRED] Press ENTER to approve transport options and generate final itinerary...")
    
    # 5. Run Phase 2: Resume execution from the paused checkpoint by passing None with the same thread_id
    print("\n▶️  [PHASE 2] Resuming graph execution from checkpoint...")
    for event in app.stream(None, config=thread_config):
        for node_name, state_update in event.items():
            print(f"✅ Completed Graph Node: [{node_name}]")
            
    # 6. Retrieve Final Output
    final_state = app.get_state(thread_config)
    print("\n" + "="*70)
    print("FINAL GENERATED ITINERARY:")
    print("="*70)
    print(final_state.values.get("final_itinerary"))