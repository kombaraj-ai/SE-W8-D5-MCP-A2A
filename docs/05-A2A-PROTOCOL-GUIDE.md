# 05 — A2A Protocol Guide

This document covers the Agent-to-Agent (A2A) protocol implementation — how the Payroll Agent is exposed via `A2AServer`, how the Orchestrator consumes it via `A2AAgent`, and how Agent Cards enable discovery.

> **Official Docs**: [strandsagents.com/docs/user-guide/concepts/multi-agent/agent-to-agent](https://strandsagents.com/docs/user-guide/concepts/multi-agent/agent-to-agent/)  
> **A2A Spec**: [a2aproject.github.io/A2A/latest](https://a2aproject.github.io/A2A/latest/)

---

## What is A2A?

The Agent-to-Agent protocol is an open standard that defines how AI agents discover, communicate, and collaborate with each other — even across different frameworks and platforms.

```
HR Agent (Strands)  ──A2A JSON-RPC──►  Payroll Agent (Strands + A2AServer)
                                            │
                                            ▼
                                       Agent Card
                                    /.well-known/agent-card.json
```

Key differences from MCP:
- **MCP** connects agents to **tools and data**
- **A2A** connects **agents to agents** as peers

---

## Creating the A2A Server (Publisher Side)

### Step 1: Build a Strands Agent with @tool Functions

```python
from strands import Agent, tool
from strands.models.bedrock import BedrockModel

@tool
def check_vacation_balance(employee_ids: list[str]) -> dict:
    """Check remaining vacation days for a list of employee IDs."""
    balances = {}
    for emp_id in employee_ids:
        rec = LEAVE_RECORDS.get(emp_id, {})
        balances[emp_id] = {
            "total_days": rec["total_days"],
            "used_days": rec["used_days"],
            "remaining_days": rec["total_days"] - rec["used_days"],
        }
    return {"vacation_balances": balances}

@tool
def submit_leave_request(employee_id: str, days: int, reason: str) -> dict:
    """Submit a new leave request for an employee."""
    return {"request_id": "LR-ABC123", "status": "submitted"}

@tool
def get_leave_summary() -> dict:
    """Get organization-wide leave utilization summary."""
    return {"employee_count": 8, "avg_utilization_pct": 27.8}
```

### Step 2: Create the Agent with BedrockModel

```python
bedrock_model = BedrockModel(
    model_id="amazon.nova-pro-v1:0",
    region_name="us-east-1",
    temperature=0.1,
)

payroll_agent = Agent(
    model=bedrock_model,
    name="Payroll & Leave Agent",
    description="Handles vacation balances, leave requests, and payroll calculations.",
    tools=[check_vacation_balance, submit_leave_request, get_leave_summary],
    system_prompt="You are a Payroll & Leave Management Agent...",
    callback_handler=None,    # ← Required for A2A server usage
)
```

**Important**: `callback_handler=None` is required when wrapping an agent in an A2AServer. Without this, the server cannot properly manage streaming.

### Step 3: Wrap in A2AServer

```python
from strands.multiagent.a2a import A2AServer

a2a_server = A2AServer(
    agent=payroll_agent,
    host="127.0.0.1",
    port=9001,
    version="1.0.0",
)

a2a_server.serve()
```

### A2AServer Configuration

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `agent` | `Agent` | Required | The Strands agent to expose |
| `host` | `str` | `"127.0.0.1"` | Host to bind to |
| `port` | `int` | `9000` | Port to listen on |
| `version` | `str` | `"0.0.1"` | Version in the Agent Card |
| `skills` | `list` | Auto-generated | Custom skill list |
| `http_url` | `str` | None | Public URL for load balancer setups |

---

## Agent Card

The `A2AServer` automatically generates and serves an Agent Card at:

```
GET http://127.0.0.1:9001/.well-known/agent-card.json
```

Example response:

```json
{
    "name": "Payroll & Leave Agent",
    "description": "Handles vacation balances, leave requests, and payroll calculations.",
    "url": "http://127.0.0.1:9001",
    "version": "1.0.0",
    "capabilities": {
        "streaming": true,
        "pushNotifications": false
    },
    "skills": [
        {
            "id": "check_vacation_balance",
            "name": "check_vacation_balance",
            "description": "Check remaining vacation days for employees",
            "tags": ["leave", "payroll"]
        },
        {
            "id": "submit_leave_request",
            "name": "submit_leave_request",
            "description": "Submit a new leave request",
            "tags": ["leave"]
        }
    ],
    "defaultInputModes": ["text"],
    "defaultOutputModes": ["text"]
}
```

Peer agents use this card to understand what the agent can do before sending tasks.

---

## Consuming A2A Agents (Client Side)

### Using A2AAgent Directly

```python
from strands.agent.a2a_agent import A2AAgent

payroll_a2a = A2AAgent(
    endpoint="http://127.0.0.1:9001",
    name="payroll_leave_agent",
)

# Synchronous invocation
result = payroll_a2a("Check vacation balance for EMP-001 and EMP-002")
print(result.message)
```

### Wrapping as a @tool for the Orchestrator

In this project, the A2AAgent is wrapped inside a `@tool` so the Orchestrator's LLM can decide when to use it:

```python
@tool
def delegate_to_payroll(request: str) -> str:
    """Delegate a leave or vacation-related request to the Payroll Agent via A2A."""
    result = payroll_a2a_agent(request)
    return str(result.message["content"][0]["text"])
```

This is the **Agent-as-Tool** pattern — one of several multi-agent patterns supported by Strands.

### Async Invocation

```python
import asyncio

async def main():
    result = await payroll_a2a.invoke_async("Get leave summary")
    print(result.message)

asyncio.run(main())
```

### Streaming Responses

```python
async def main():
    async for event in payroll_a2a.stream_async("Check balance for EMP-001"):
        if "data" in event:
            print(event["data"], end="", flush=True)

asyncio.run(main())
```

### Fetching the Agent Card Programmatically

```python
import asyncio

async def main():
    card = await payroll_a2a.get_agent_card()
    print(f"Agent: {card.name}")
    print(f"Skills: {card.skills}")

asyncio.run(main())
```

---

## Multi-Agent Patterns

Strands supports several patterns for combining agents. This project uses **Agent-as-Tool**, but others are available:

| Pattern | Description | Code |
|---------|-------------|------|
| **Agent-as-Tool** (used here) | Wrap A2AAgent in @tool for LLM-driven routing | `@tool def delegate(): a2a_agent(...)` |
| **Graph** | DAG-based pipeline with nodes | `Graph().add_node(agent1).add_edge(...)` |
| **Swarm** | Dynamic handoffs between agents | `Swarm(agents=[...])` |
| **Workflow** | Sequential/parallel execution | `Workflow().step(agent1).step(agent2)` |

---

## Adding a New A2A Agent

To add a third agent (e.g., a Recruitment Agent):

### Step 1: Create the agent file

```python
# recruitment_server/server.py
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands.multiagent.a2a import A2AServer

@tool
def search_open_positions(department: str) -> list[dict]:
    """Search open positions by department."""
    return [{"title": "Senior Dev", "department": department, "status": "open"}]

agent = Agent(
    model=BedrockModel(model_id="amazon.nova-pro-v1:0"),
    tools=[search_open_positions],
    name="Recruitment Agent",
    description="Handles job postings and candidate search.",
    callback_handler=None,
)

server = A2AServer(agent=agent, port=9002)
server.serve()
```

### Step 2: Add A2AAgent to the orchestrator

```python
recruitment_a2a = A2AAgent(endpoint="http://127.0.0.1:9002")

@tool
def delegate_to_recruitment(request: str) -> str:
    """Delegate recruitment-related requests to the Recruitment Agent."""
    return str(recruitment_a2a(request).message["content"][0]["text"])

hr_agent = Agent(
    model=bedrock_model,
    tools=[mcp_client, delegate_to_payroll, delegate_to_recruitment],
    system_prompt="... Use delegate_to_recruitment for job postings and hiring ...",
)
```

### Step 3: Start all servers

```bash
python -m a2a_server.server          # Payroll on :9001
python -m recruitment_server.server   # Recruitment on :9002
streamlit run app.py                  # Frontend
```

---

## Security Considerations

- **Authentication**: The A2A protocol supports auth via the Agent Card. In production, configure `auth_required: true` and use OAuth2 or API keys.
- **Network isolation**: Deploy A2A servers in private subnets and use VPC endpoints.
- **Input validation**: Always validate tool inputs in the @tool functions — the LLM may pass unexpected values.
- **Rate limiting**: Use `A2AServer` with custom `task_store` and `queue_manager` for rate control.
