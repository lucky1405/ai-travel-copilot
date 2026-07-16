import os
import json
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from dotenv import load_dotenv
from fastapi.middleware.cors import CORSMiddleware
from langchain_core.messages import HumanMessage
from graph.workflow import app


load_dotenv()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

server = FastAPI(
    title="AI Travel Agent API",
    description="Autonomous Multi-Modal Travel Copilot powered by LangGraph & Groq",
    version="1.0.0"
)

# Request Schemas
class ChatRequest(BaseModel):
    query: str
    thread_id: str = "default_thread"
    max_budget_inr: Optional[int] = None

class ResumeRequest(BaseModel):
    thread_id: str
    action: str = "approve" # Can be extended to handle custom user overrides


# def event_generator(state_input: Optional[dict], thread_config: dict):
#     """
#     Generator function that runs LangGraph and yields SSE-compatible event strings.
#     Format required by SSE: 'data: <json_string>\n\n'
#     """
#     try:
#         # Stream events from LangGraph
#         for event in app.stream(state_input, config=thread_config):
#             for node_name, state_update in event.items():
                
#                 # 1. SAFETY CHECK: Skip internal system tuples like '__interrupt__'
#                 if not isinstance(state_update, dict):
#                     continue
                
#                 # Check what type of output we got from the node
#                 messages = state_update.get("messages", [])
#                 latest_msg = ""
#                 if messages and hasattr(messages[-1], "content"):
#                     latest_msg = messages[-1].content
                
#                 payload = {
#                     "event": "node_completion",
#                     "node": node_name,
#                     "message_preview": latest_msg[:150] + "..." if len(latest_msg) > 150 else latest_msg
#                 }
#                 yield f"data: {json.dumps(payload)}\n\n"
        
#         # After stream loop finishes, check if the graph paused at an interrupt point
#         current_state = app.get_state(thread_config)
#         if current_state.next:
#             payload = {
#                 "event": "hitl_paused",
#                 "next_node": current_state.next,
#                 "status": "PAUSED_FOR_HUMAN_APPROVAL",
#                 "message": "Graph execution paused before itinerary generation. Send approval to resume."
#             }
#             yield f"data: {json.dumps(payload)}\n\n"
#         else:
#             # Graph finished completely
#             final_itinerary = current_state.values.get("final_itinerary")
#             payload = {
#                 "event": "graph_complete",
#                 "status": "SUCCESS",
#                 "final_itinerary": final_itinerary
#             }
#             yield f"data: {json.dumps(payload)}\n\n"
            
#     except Exception as e:
#         error_payload = {"event": "error", "message": str(e)}
#         yield f"data: {json.dumps(error_payload)}\n\n"




def event_generator(state_input: Optional[dict], thread_config: dict):
    """
    Generator function that runs LangGraph and yields SSE-compatible event strings.
    Format required by SSE: 'data: <json_string>\n\n'
    """
    try:
        for event in app.stream(state_input, config=thread_config):
            for node_name, state_update in event.items():
                
                if not isinstance(state_update, dict):
                    continue
                
                messages = state_update.get("messages", [])
                latest_msg = ""
                if messages and hasattr(messages[-1], "content"):
                    latest_msg = messages[-1].content
                
                payload = {
                    "event": "node_completion",
                    "node": node_name,
                    "message_preview": latest_msg[:150] + "..." if len(latest_msg) > 150 else latest_msg,
                    "full_text": latest_msg 
                }
                yield f"data: {json.dumps(payload)}\n\n"

        current_state = app.get_state(thread_config)
        if current_state.next:
            payload = {
                "event": "hitl_paused",
                "next_node": current_state.next,
                "status": "PAUSED_FOR_HUMAN_APPROVAL",
                "message": "Graph execution paused before itinerary generation. Send approval to resume."
            }
            yield f"data: {json.dumps(payload)}\n\n"
        else:

            final_itinerary = current_state.values.get("final_itinerary")
            payload = {
                "event": "graph_complete",
                "status": "SUCCESS",
                "final_itinerary": final_itinerary
            }
            yield f"data: {json.dumps(payload)}\n\n"
            
    except Exception as e:
        error_payload = {"event": "error", "message": str(e)}
        yield f"data: {json.dumps(error_payload)}\n\n"





@server.post("/api/chat/stream")
async def start_chat_stream(request: ChatRequest):
    """
    Starts graph execution for a user query and streams node progress via SSE.
    """
    thread_config = {"configurable": {"thread_id": request.thread_id}}
    initial_state = {
        "messages": [HumanMessage(content=request.query)],
        "final_itinerary": None,
        "max_budget_inr": request.max_budget_inr
    }
    
    return StreamingResponse(
        event_generator(initial_state, thread_config),
        media_type="text/event-stream"
    )


@server.post("/api/chat/resume")
async def resume_chat_stream(request: ResumeRequest):
    """
    Resumes graph execution from a paused HITL checkpoint.
    Passing None as the input state tells LangGraph to continue from where it stopped.
    """
    thread_config = {"configurable": {"thread_id": request.thread_id}}
    

    current_state = app.get_state(thread_config)
    if not current_state.next:
        raise HTTPException(status_code=400, detail="No paused checkpoint found for this thread_id.")
        
    return StreamingResponse(
        event_generator(None, thread_config),
        media_type="text/event-stream"
    )


if __name__ == "__main__":
    import uvicorn
    print("\n🚀 Starting AI Travel Agent API Server on http://127.0.0.1:8000")
    uvicorn.run(server, host="127.0.0.1", port=8000)