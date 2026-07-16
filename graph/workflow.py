from typing import Literal
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode
from graph.state import AgentState
from graph.nodes import financial_guardrail_node, budget_alert_node
from graph.nodes import supervisor_node, itinerary_node, financial_guardrail_node, budget_alert_node
from langgraph.checkpoint.memory import MemorySaver
from tools import travel_tools
import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver

def route_supervisor(state: AgentState) -> Literal["tools", "itinerary"]:
    """
    Determines whether to execute tools or move to itinerary planning.
    Includes a hardcoded Circuit Breaker to prevent infinite tool loops.
    """
    messages = state["messages"]
    last_message = messages[-1]
    
    if hasattr(last_message , "tool_calls") and len(last_message.tool_calls) > 0 :
        if len(messages) > 8 :
            print(" [CIRCUIT BREAKER] Max reasoning steps reached. Forcing progression to itinerary.")
            return "itinerary"
        return "tools"
    return "itinerary"

def route_budget_audit(state : AgentState) -> Literal["budget_alert", "supervisor"] :
    """
    If budget is exceeded, pause at alert.
    If budget passed, return to SUPERVISOR so it can execute cascading tools (Weather/Hotels)!
    """
    if state.get("budget_exceeded", False) :
        return "budget_alert"
    return "supervisor"


workflow = StateGraph(AgentState)

workflow.add_node("supervisor", supervisor_node)
workflow.add_node("tools", ToolNode(travel_tools))
workflow.add_node("financial_guardrail", financial_guardrail_node)
workflow.add_node("budget_alert", budget_alert_node)
workflow.add_node("itinerary", itinerary_node)

workflow.add_edge(START, "supervisor")
workflow.add_conditional_edges("supervisor", route_supervisor)
workflow.add_edge("tools", "financial_guardrail")
workflow.add_conditional_edges(
    "financial_guardrail", 
    route_budget_audit,
    {
        "budget_alert": "budget_alert",
        "supervisor": "supervisor"
    }
)
workflow.add_edge("budget_alert", END)
workflow.add_edge("itinerary" , END)

# memory = MemorySaver()
conn = sqlite3.connect("travel_agent_state.db", check_same_thread=False)
memory = SqliteSaver(conn)

app = workflow.compile(
    checkpointer = memory,
    interrupt_before = ["budget_alert","itinerary"]
)