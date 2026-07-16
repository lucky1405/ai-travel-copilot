from typing import TypedDict, Annotated, List, Optional, Dict, Any
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

class AgentState(TypedDict) :
    messages : Annotated[List[BaseMessage], add_messages]
    max_budget_inr : Optional[int]

    flight_options : List[Dict[str, Any]]
    selected_flight : Optional[Dict[str, Any]]

    hotel_options : List[Dict[str, Any]]
    selected_hotel : Optional[Dict[str,Any]]


    lowest_fair_found : Optional[int]
    budget_exceeded : bool
    final_itinerary: Optional[str]