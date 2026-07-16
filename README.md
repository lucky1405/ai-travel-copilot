#  AI Travel Copilot

An autonomous, multi-agent style travel concierge built using a cyclical **LangGraph ReAct architecture**. The system features real-time **Server-Sent Events (SSE) streaming**, an interactive **Streamlit dashboard**, **SQLite persistent state management**, and strict **financial budget guardrails** with **Human-in-the-Loop (HITL)** controls.

---

##  Architecture Overview

This project is built using a modern decoupled architecture separating a heavy-lifting orchestration agent from a reactive frontend.

```text
┌─────────────────────────┐             ┌──────────────────────────────┐
│  Streamlit Frontend     │             │       FastAPI Backend        │
│                         │  HTTP Post  │                              │
│  ┌───────────────────┐  │────────────>│  ┌────────────────────────┐  │
│  │   Dynamic UI      │  │             │  │  LangGraph ReAct Loop  │  │
│  └───────────────────┘  │<────────────│  └────────────────────────┘  │
│  ┌───────────────────┐  │  SSE Stream │  ┌────────────────────────┐  │
│  │  Data Dashboard   │  │             │  │   SQLite Persistence   │  │
│  └───────────────────┘  │             │  └────────────────────────┘  │
└─────────────────────────┘             └──────────────────────────────┘
```



- Backend Node Orchestration: Powered by a cyclic ReAct state graph using LangGraph. The LLM intelligently decides when to invoke external tools dynamically based on user prompts.

- Asynchronous Streaming: Implements Server-Sent Events (SSE) to deliver granular node execution logs and live text outputs straight to the frontend client.

- Persistent Storage: Uses a transactional SQLite checkpointer to snapshot agent states, providing robust historical memory across individual threads.

- Deterministic Safety: Includes inline financial compliance checks that compare live resource pricing arrays against a user-defined ceiling budget.


## Key Features
- Dynamic Live Data Dashboard: Intercepts real-time streaming tokens from flight, hotel, and weather tool nodes to display interactive tabular elements inside a beautiful 3-column UI layout.

- Human-in-the-Loop (HITL) Interrupts: Automatically pauses execution graph progression when financial ceilings are hit or final itinerary steps are drafted, requiring explicit client-side authorization (Approve / Reject) to advance.

- Stateful Memory Isolation: Thread-scoped database configurations keep multi-user or individual historic sessions completely separate and pullable via conversational memory IDs.

- Full Observability Matrix: Fully piped into LangSmith, allowing for tracing evaluation, system latency analysis, and precise debugging of tool token usage.