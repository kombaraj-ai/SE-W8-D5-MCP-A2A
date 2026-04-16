# 03 — Strands Agent Guide

Deep dive into the HR Orchestrator Agent — how it uses `Agent`, `@tool`, `BedrockModel`, `MCPClient`, and `A2AAgent` from the Strands Agents SDK.

> **Official Docs**: [strandsagents.com/docs/user-guide/quickstart/overview](https://strandsagents.com/docs/user-guide/quickstart/overview/)

---

## Core Concepts

The AWS Strands Agents SDK follows a **model-driven** philosophy: you define tools and a system prompt, and the model handles orchestration. There are no workflow graphs, no step definitions, and no pipeline DSLs. The agent loop runs until the model produces a final response.

```
┌───────────────────────────────────────┐
│              AGENT LOOP               │
│                                       │
│  1. Send messages to model            │
│  2. Model returns text or tool calls  │
│  3. If tool call → execute tool       │
│  4. Append tool result to messages    │
│  5. Go to step 1                      │
│  6. If text → return final response   │
└───────────────────────────────────────┘
```

---

## BedrockModel — LLM Provider

The `BedrockModel` class provides integration with Amazon Bedrock. It handles streaming, tool use, caching, and guardrails.

```python
from strands.models.bedrock import BedrockModel

bedrock_model = BedrockModel(
    model_id="amazon.nova-pro-v1:0",
    region_name="us-east-1",
    temperature=0.2,
    max_tokens=4096,
)
```

### Configuration Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `model_id` | `str` | Claude Sonnet 4 | The Bedrock model ID |
| `region_name` | `str` | `AWS_REGION` env var or `us-west-2` | AWS region for Bedrock |
| `temperature` | `float` | — | Controls randomness (0.0 = deterministic) |
| `max_tokens` | `int` | — | Maximum tokens in the response |
| `streaming` | `bool` | `True` | Enable/disable response streaming |
| `stop_sequences` | `list[str]` | — | Sequences that stop generation |

### Why BedrockModel?

- **Default provider**: Strands uses BedrockModel by default when no model is specified
- **Native tool support**: Bedrock's Converse API supports tool use natively
- **Credential resolution**: Uses boto3's credential chain (env vars, profiles, IAM roles)
- **Cross-region inference**: Supports `us.`, `eu.` prefixed model IDs for global inference

---

## @tool Decorator — Custom Tools

The `@tool` decorator turns any Python function into an agent tool. The function signature becomes the tool's parameter schema, and the docstring becomes the tool description the LLM sees.

```python
from strands import tool

@tool
def delegate_to_payroll(request: str) -> str:
    """Delegate a leave or vacation-related request to the Payroll & Leave Agent via A2A.

    Use this tool when the user asks about:
    - Vacation balances or remaining leave days
    - Submitting leave requests
    - Organization-wide leave statistics

    Args:
        request: The natural language request to send to the Payroll Agent.

    Returns:
        The Payroll Agent's response as a string.
    """
    result = payroll_a2a_agent(request)
    return str(result.message["content"][0]["text"])
```

### How @tool Works

1. **Schema Generation**: Strands inspects the function signature and type hints to generate a JSON Schema for the LLM
2. **Docstring as Description**: The entire docstring is sent to the model so it knows when and how to use the tool
3. **Automatic Invocation**: When the model decides to call this tool, the agent loop executes the function and feeds the result back

### Best Practices for @tool

- **Write detailed docstrings** — the model reads them to decide when to use the tool
- **Use type hints** — `str`, `int`, `list[str]`, `dict` are all supported
- **Return serializable data** — strings, dicts, or lists that the model can interpret
- **Handle errors gracefully** — return error messages rather than raising exceptions

---

## MCPClient — External Tool Access

The `MCPClient` connects to an MCP server and makes its tools available to the Strands agent. The HR Orchestrator uses the **managed integration** pattern where the client is passed directly to the Agent constructor.

```python
from strands.tools.mcp import MCPClient
from mcp import stdio_client, StdioServerParameters

mcp_client = MCPClient(
    lambda: stdio_client(
        StdioServerParameters(
            command="python",
            args=["mcp_server/server.py"],
        )
    )
)
```

### Integration Patterns

**Managed Integration (used in this project)**:

```python
# MCPClient is passed directly — lifecycle managed automatically
agent = Agent(tools=[mcp_client])
```

The agent automatically starts the MCP server subprocess, discovers tools, and shuts down when done.

**Manual Context Management**:

```python
# For explicit lifecycle control
with mcp_client:
    tools = mcp_client.list_tools_sync()
    agent = Agent(tools=tools)
    agent("query here")  # Must be within the 'with' block
```

### Transport Options

| Transport | Use Case | Code |
|-----------|----------|------|
| **stdio** | Local subprocess (used here) | `stdio_client(StdioServerParameters(...))` |
| **Streamable HTTP** | Remote HTTP server | `streamablehttp_client("http://host/mcp")` |
| **SSE** | Server-Sent Events | `sse_client("http://host/sse")` |

---

## A2AAgent — Cross-Agent Communication

The `A2AAgent` wraps the A2A protocol and provides a familiar agent-like interface to invoke remote agents.

```python
from strands.agent.a2a_agent import A2AAgent

payroll_a2a_agent = A2AAgent(
    endpoint="http://127.0.0.1:9001",
    name="payroll_leave_agent",
)

# Invoke like a regular agent
result = payroll_a2a_agent("Check vacation balance for EMP-001")
print(result.message)
```

### How A2AAgent Works

1. **Lazy Connection**: The Agent Card is fetched on the first invocation
2. **Agent Card Discovery**: GET `/.well-known/agent-card.json` to learn capabilities
3. **Task Submission**: JSON-RPC message sent to the A2A endpoint
4. **Response Parsing**: The result is returned as an `AgentResult`, just like a local agent

### Configuration

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `endpoint` | `str` | Required | Base URL of the remote A2A agent |
| `name` | `str` | From Agent Card | Agent name |
| `description` | `str` | From Agent Card | Agent description |
| `timeout` | `int` | 300 | HTTP timeout in seconds |

---

## Agent Construction — Putting It Together

The final `Agent` constructor combines all components:

```python
from strands import Agent

hr_agent = Agent(
    model=bedrock_model,          # BedrockModel → Claude Sonnet
    tools=[
        mcp_client,               # MCPClient → 4 employee data tools
        delegate_to_payroll,      # @tool → A2A delegation
    ],
    system_prompt="""You are an HR Operations Agent...""",
)
```

### What Happens When You Call `hr_agent("Find Python devs")`

1. The system prompt + user message are sent to BedrockModel
2. Claude Sonnet analyzes the request
3. Claude calls `get_skills(skill="Python")` — routed through MCPClient to FastMCP
4. The MCP tool result is appended to the conversation
5. Claude calls `get_employee_records(ids=[...])` — another MCP tool call
6. Claude calls `delegate_to_payroll("Check vacation balance for ...")` — routed through A2AAgent to the Payroll server
7. All results collected, Claude generates the final response
8. The `AgentResult` is returned to the caller

The entire flow is **model-driven**. Claude decides which tools to call, in what order, and how to combine the results. The system prompt provides guidance, but the model handles orchestration.

---

## Customization Points

### Change the LLM Model

```python
# Use a different Bedrock model
bedrock_model = BedrockModel(model_id="us.anthropic.claude-3-7-sonnet-20250219-v1:0")

# Use OpenAI instead
from strands.models.openai import OpenAIModel
openai_model = OpenAIModel(client_args={"api_key": "sk-..."}, model_id="gpt-4o")
agent = Agent(model=openai_model, tools=[...])
```

### Add More Tools

```python
@tool
def search_by_department(department: str) -> list[dict]:
    """Search employees by department name."""
    return [e for e in EMPLOYEES if e["department"].lower() == department.lower()]

# Add to the agent
agent = Agent(model=bedrock_model, tools=[mcp_client, delegate_to_payroll, search_by_department])
```

### Add Conversation Memory

```python
from strands.agent.conversation_manager import SlidingWindowConversationManager

agent = Agent(
    model=bedrock_model,
    tools=[mcp_client, delegate_to_payroll],
    conversation_manager=SlidingWindowConversationManager(window_size=10),
)
```
