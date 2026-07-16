# graph/nodes.py
import os
import json
from tools import travel_tools
from langchain_core.messages import AIMessage
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage
from graph.state import AgentState
from tools.flight_tool import search_flights
from tools.train_tool import search_trains
from datetime import datetime

load_dotenv()


llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0
)

# tools = [search_flights, search_trains]
llm_with_tools = llm.bind_tools(travel_tools)

def supervisor_node(state: AgentState):
    """
    Analyzes the user request. If schedule lookups are needed, invokes tool calls.
    """
    print("\n [NODE: Supervisor] Checking conversation & determining tool requirements...")
    
    today_str = datetime.now().strftime("%Y-%m-%d (%A)")

    system_prompt = f"""You are an expert Enterprise Travel Supervisor AI. Today's date is {today_str}.

Your mission is to orchestrate multi-modal tools to plan comprehensive trips.
CRITICAL: NEVER call a tool if the required data is already present in the conversation history above!

Follow this exact Step-by-Step Execution logic:
STEP 1 - TRANSIT: If you HAVEN'T searched for transit yet, call `search_flights`. (Do not repeat if data is already in history).
STEP 2 - WEATHER & HOTELS: Once transit data is successfully retrieved, calculate the remaining budget. Then, call BOTH `get_weather_forecast` and `search_hotels` in the same turn.
STEP 3 - FINISH: Once transit, weather, and lodging data are all gathered, do NOT call any more tools. Provide a brief summary of the context gathered.

Always check the message history before deciding your next move."""

    messages = [SystemMessage(content=system_prompt)] + state["messages"]
    response = llm_with_tools.invoke(messages)
    return {"messages": [response]}


def itinerary_node(state: AgentState):
    """
    Synthesizes retrieved flight/train data and builds a logical day-by-day itinerary.
    """
    print("\n [NODE: Itinerary Planner] Building structured day-by-day schedule...")
    
    planner_prompt = """You are a Master Travel Itinerary Architect.
Review the conversation history above, paying close attention to the user's destination, trip duration, and the retrieved flight/train schedules.

Your goal is to construct a comprehensive, realistic Day-by-Day Itinerary:
1. Recommended Transit: Recommend the best flight or train option found in the tool results based on timing and value.
2. Check-In & Acclimatization: Account for arrival times logically (e.g., don't schedule a beach trek 10 minutes after a 14-hour train ride).
3. Day-by-Day Breakdown: For each day, specify Morning, Afternoon, and Evening activities.
4. Departure Plan: Wrap up the final day aligning with return travel timings.

Format your output clearly using clean Markdown headings and bullet points."""

    messages = state["messages"] + [SystemMessage(content=planner_prompt)]
    response = llm.invoke(messages)
    
    return {
        "messages": [response],
        "final_itinerary": response.content
    }


def financial_guardrail_node(state: AgentState):
    """
    Scans tool outputs for pricing data and compares against user budget limit.
    Handles both raw Python objects and JSON string contents.
    """
    print("\n [NODE: Financial Guardrail] Auditing retrieved fares against budget limit...")
    
    messages = state["messages"]
    max_budget = state.get("max_budget_inr")
    
    if not max_budget:
        print("  -> No budget ceiling defined. Proceeding.")
        return {"budget_exceeded": False, "lowest_fare_found": None}
        
    lowest_fare = float('inf')
    
    for msg in messages:
        # Check if the message comes from a tool
        if msg.type == "tool" or hasattr(msg, "tool_call_id"):
            content = msg.content
            data = None
            
            # Case A: Content is already a Python list or dict
            if isinstance(content, (list, dict)):
                data = content
            # Case B: Content is a JSON string
            elif isinstance(content, str):
                try:
                    data = json.loads(content)
                except Exception:
                    continue
            
            # Extract prices from the parsed structure
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        # Look for price keys across flight or train outputs
                        price = item.get("price_inr") or item.get("approx_fare_3a_inr") or item.get("price")
                        if price and isinstance(price, (int, float)):
                            if price < lowest_fare:
                                lowest_fare = price

    if lowest_fare == float('inf'):
        print("  -> Could not extract numerical fares from tool outputs. Passing to Itinerary.")
        return {"lowest_fare_found": None, "budget_exceeded": False}
        
    print(f"  -> Lowest Fare Found: ₹{lowest_fare} | Max Budget: ₹{max_budget}")
    
    if lowest_fare > max_budget:
        print(" [AUDIT ALERT] Fare exceeds budget ceiling!")
        return {"lowest_fare_found": lowest_fare, "budget_exceeded": True}
        
    return {"lowest_fare_found": lowest_fare, "budget_exceeded": False}


def budget_alert_node(state: AgentState):
    """
    Outputs a structured warning when fares exceed budget, awaiting human override.
    """
    lowest = state.get("lowest_fare_found", "N/A")
    budget = state.get("max_budget_inr", "N/A")
    
    alert_msg = (
        f" **Budget Guardrail Alert**\n\n"
        f"The cheapest transport option retrieved starts at **₹{lowest}**, which exceeds your stated limit of **₹{budget}**.\n\n"
        f"How would you like to proceed?\n"
        f"1. **Approve Overage**: Reply with *'approve'* to generate the itinerary anyway.\n"
        f"2. **Switch Mode**: Reply with *'check trains'* or *'check flights'* for cheaper alternatives."
    )
    return {"messages": [AIMessage(content=alert_msg)]}   