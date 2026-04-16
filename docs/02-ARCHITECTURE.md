# 02 — Architecture

This document describes the system architecture, component interactions, and data flow of the Enterprise HR Agent System.

---

## High-Level Design

The system follows a **distributed multi-agent architecture** with three protocol layers:

![](HLD.png)

---

## Component Breakdown

### 1. HR Orchestrator Agent

**File**: `agents/hr_orchestrator.py`

This is the central agent that receives user queries and orchestrates the entire pipeline. It is built using four core Strands SDK components:

| Component | Class/Import | Purpose |
|-----------|-------------|---------|
| LLM Provider | `BedrockModel` from `strands.models.bedrock` | Sends prompts to Claude Sonnet on Amazon Bedrock |
| MCP Integration | `MCPClient` from `strands.tools.mcp` | Connects to the FastMCP server for employee data tools |
| A2A Integration | `A2AAgent` from `strands.agent.a2a_agent` | Discovers and delegates to the Payroll Agent |
| Tool Creation | `@tool` from `strands` | Wraps `delegate_to_payroll()` as a callable tool |
| Agent Core | `Agent` from `strands` | The agent loop that ties everything together |

**Key Design Decision**: The `MCPClient` is passed directly to the `Agent(tools=[...])` constructor. Strands automatically manages the MCP connection lifecycle (managed integration pattern).

### 2. MCP Server

**File**: `mcp_server/server.py`

A standalone MCP server built with `FastMCP` from the MCP Python SDK. It exposes four tools:

| Tool | Signature | Description |
|------|-----------|-------------|
| `get_skills` | `(skill: str) → list[dict]` | Search employees by skill name |
| `get_employee_records` | `(employee_ids: list[str]) → dict` | Retrieve full records by IDs |
| `list_all_skills` | `() → list[str]` | List all unique skills in the org |
| `get_department_stats` | `() → dict` | Headcount breakdown by department |

**Transport**: stdio — the MCPClient launches this server as a subprocess and communicates over stdin/stdout.

### 3. Payroll & Leave A2A Server

**File**: `a2a_server/server.py`

A Strands Agent wrapped in an `A2AServer`. It has its own `BedrockModel` instance and three `@tool` functions:

| Tool | Signature | Description |
|------|-----------|-------------|
| `check_vacation_balance` | `(employee_ids: list[str]) → dict` | Look up remaining vacation days |
| `submit_leave_request` | `(employee_id: str, days: int, reason: str) → dict` | Submit a leave request |
| `get_leave_summary` | `() → dict` | Organization-wide leave statistics |

**A2A Server Features**:
- Publishes an **Agent Card** at `/.well-known/agent-card.json`
- Accepts **JSON-RPC tasks** from peer agents
- Supports **streaming responses** by default

### 4. Data Layer

**File**: `data/employees.py`

Contains two mock datasets:

- **`EMPLOYEES`** — 8 employee records with fields: `id`, `name`, `role`, `department`, `skills`, `email`, `hire_date`, `location`
- **`LEAVE_RECORDS`** — Keyed by employee ID with fields: `total_days`, `used_days`, `sick_days_used`, `pending_requests`

In production, replace these with database queries (PostgreSQL, DynamoDB, etc.).

---

## Data Flow — End-to-End Query

Here is the step-by-step flow when a user asks: *"Find a developer with Python skills and check their remaining vacation days"*

```
Step 1 ─ USER → STRANDS AGENT
   User submits query via Streamlit or direct invocation.
   The Agent receives it and sends it to BedrockModel (Claude Sonnet).

Step 2 ─ STRANDS AGENT → BEDROCK MODEL
   Claude analyzes the query and decides to call get_skills(skill="Python").
   The agent loop invokes this MCP tool automatically.

Step 3 ─ STRANDS AGENT → MCP CLIENT → FastMCP SERVER
   MCPClient sends the tool call over stdio to the FastMCP server.
   The server executes get_skills("Python") against the EMPLOYEES data.
   Returns: 7 matching employees.

Step 4 ─ STRANDS AGENT → MCP CLIENT → FastMCP SERVER
   Claude decides it needs full records.
   MCPClient calls get_employee_records(["EMP-001", "EMP-002", ...]).
   Returns: Full employee profiles.

Step 5 ─ STRANDS AGENT → @tool → A2AAgent → A2A SERVER
   Claude sees the query mentions "remaining vacation days".
   It calls delegate_to_payroll() which invokes A2AAgent(endpoint).
   The A2AAgent:
     a. Fetches the Agent Card from /.well-known/agent-card.json
     b. Sends a JSON-RPC task to the Payroll Agent
     c. The Payroll Agent's BedrockModel decides to call check_vacation_balance()
     d. Returns vacation data for all matched employees

Step 6 ─ STRANDS AGENT → BEDROCK MODEL → USER
   Claude receives all tool results (MCP + A2A).
   Synthesizes a structured response combining employee profiles with
   vacation balances.
   Returns the final answer to the user.
```

---

## Protocol Comparison

| Feature | MCP | A2A |
|---------|-----|-----|
| **Purpose** | Connect agents to tools & data | Connect agents to agents |
| **Pattern** | Client-server (tool invocation) | Peer-to-peer (task delegation) |
| **Discovery** | Tool listing via `list_tools()` | Agent Card at `/.well-known/agent-card.json` |
| **Transport** | stdio, HTTP, SSE | HTTP JSON-RPC |
| **Strands Integration** | `MCPClient` → pass to `Agent(tools=[...])` | `A2AAgent(endpoint=...)` → invoke like an Agent |
| **Server-side** | `FastMCP` with `@mcp.tool` | `A2AServer(agent=strands_agent)` |

---

## Why This Architecture

**Separation of Concerns**: Each agent has a single responsibility. The HR agent orchestrates; the MCP server provides data; the Payroll agent handles leave logic.

**Protocol Standards**: MCP and A2A are open protocols. Any MCP-compatible client can consume the HR tools. Any A2A-compatible agent can talk to the Payroll agent — regardless of what framework it was built with.

**Model-Driven Orchestration**: The Strands agent loop lets the LLM decide which tools to call and in what order. No hardcoded workflow graphs, no step definitions. The system prompt and tool descriptions guide the model's decisions.

**Independent Scaling**: The MCP server, A2A server, and orchestrator can be deployed and scaled independently — different containers, different Lambda functions, different regions.
