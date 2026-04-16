# Week 8 -> Day 5 -> MCP + A2A

# Enterprise HR & Employee Operations System

A distributed multi-agent system built with the **AWS Strands Agents SDK**, **Model Context Protocol (MCP)**, and **Agent-to-Agent (A2A) Protocol**.

## Table of Contents

| Document | Description |
|----------|-------------|
| [01-GETTING-STARTED.md](docs/01-GETTING-STARTED.md) | Prerequisites, installation, first run walkthrough |
| [02-ARCHITECTURE.md](docs/02-ARCHITECTURE.md) | System design, component interactions, data flow diagrams |
| [03-STRANDS-AGENT-GUIDE.md](docs/03-STRANDS-AGENT-GUIDE.md) | Deep dive into the HR Orchestrator Agent — `Agent`, `@tool`, `BedrockModel` |
| [04-MCP-SERVER-GUIDE.md](docs/04-MCP-SERVER-GUIDE.md) | MCP Server implementation — `FastMCP`, `@mcp.tool`, `MCPClient` integration |
| [05-A2A-PROTOCOL-GUIDE.md](docs/05-A2A-PROTOCOL-GUIDE.md) | A2A setup — `A2AServer`, `A2AAgent`, Agent Cards, cross-agent delegation |
| [06-STREAMLIT-FRONTEND.md](docs/06-STREAMLIT-FRONTEND.md) | Frontend guide — tabs, simulation engine, theming, customization |
| [07-API-REFERENCE.md](docs/07-API-REFERENCE.md) | Complete reference for all tools, functions, data models, and configurations |
| [08-DEPLOYMENT-GUIDE.md](docs/08-DEPLOYMENT-GUIDE.md) | Production deployment on AWS Lambda, Fargate, EKS, Docker |
| [09-TROUBLESHOOTING.md](docs/09-TROUBLESHOOTING.md) | Common issues, debugging, FAQ |

---

**Project**: Enterprise HR & Employee Operations System  
**SDK**: [Strands Agents SDK](https://strandsagents.com/) v0.1+  



---

## Strands SDK Components Used

| Component | Import | Role |
|-----------|--------|------|
| `Agent` | `from strands import Agent` | Core agent class with built-in agent loop |
| `@tool` | `from strands import tool` | Decorator to turn any function into an agent tool |
| `BedrockModel` | `from strands.models.bedrock import BedrockModel` | Amazon Bedrock LLM provider (Claude Sonnet) |
| `MCPClient` | `from strands.tools.mcp import MCPClient` | Connects to MCP servers for external tools |
| `FastMCP` | `from mcp.server import FastMCP` | MCP server framework with `@mcp.tool` |
| `A2AAgent` | `from strands.agent.a2a_agent import A2AAgent` | Consumes remote agents via A2A protocol |
| `A2AServer` | `from strands.multiagent.a2a import A2AServer` | Exposes a Strands agent over A2A protocol |
| `stdio_client` | `from mcp import stdio_client, StdioServerParameters` | MCP stdio transport for subprocess servers |

---

## Architecture

![](docs/Architecture.png)

## Project Structure

```
enterprise-hr-agents/
├── app.py                        # Streamlit frontend
├── requirements.txt              # Dependencies (strands-agents, mcp, etc.)
├── README.md
├── .streamlit/config.toml        # Dark theme config
├── agents/
│   ├── __init__.py
│   └── hr_orchestrator.py        # HR Agent: Agent + BedrockModel + MCPClient + A2AAgent
├── mcp_server/
│   ├── __init__.py
│   └── server.py                 # FastMCP server with @mcp.tool decorators
├── a2a_server/
│   ├── __init__.py
│   └── server.py                 # Payroll Agent: Agent + BedrockModel + A2AServer
├── data/
│   ├── __init__.py
│   └── employees.py              # Mock employee database
└── static/
    └── styles.css                # Custom Streamlit theme
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure AWS Credentials (for BedrockModel)

```bash
export AWS_ACCESS_KEY_ID="your-key"
export AWS_SECRET_ACCESS_KEY="your-secret"
export AWS_REGION="us-east-1"
```

### 3. Start the Payroll A2A Server

```bash
python -m a2a_server.server
# → Listening on http://127.0.0.1:9001
# → Agent Card: http://127.0.0.1:9001/.well-known/agent-card.json
```

### 4. Run the Streamlit App

```bash
streamlit run app.py
# → Opens at http://localhost:8501
```

### 5. (Optional) Run the Orchestrator Directly

```bash
python -m agents.hr_orchestrator
# → Runs the HR agent pipeline end-to-end
```

## How It Works

### 1. HR Orchestrator Agent (`agents/hr_orchestrator.py`)

```python
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands.tools.mcp import MCPClient
from strands.agent.a2a_agent import A2AAgent
from mcp import stdio_client, StdioServerParameters

bedrock_model = BedrockModel(model_id="amazon.nova-pro-v1:0")
mcp_client = MCPClient(lambda: stdio_client(StdioServerParameters(command="python", args=["mcp_server/server.py"])))
payroll_a2a = A2AAgent(endpoint="http://127.0.0.1:9001")

@tool
def delegate_to_payroll(request: str) -> str:
    """Delegate to Payroll Agent via A2A."""
    return str(payroll_a2a(request).message["content"][0]["text"])

hr_agent = Agent(model=bedrock_model, tools=[mcp_client, delegate_to_payroll])
hr_agent("Find Python devs and check vacation days")
```

### 2. MCP Server (`mcp_server/server.py`)

```python
from mcp.server import FastMCP

mcp = FastMCP("hr-employee-tools")

@mcp.tool(description="Search employees by skill.")
def get_skills(skill: str) -> list[dict]: ...

@mcp.tool(description="Get employee records by IDs.")
def get_employee_records(employee_ids: list[str]) -> dict: ...

mcp.run(transport="stdio")
```

### 3. Payroll A2A Agent (`a2a_server/server.py`)

```python
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands.multiagent.a2a import A2AServer

@tool
def check_vacation_balance(employee_ids: list[str]) -> dict: ...

payroll_agent = Agent(
    model=BedrockModel(model_id="amazon.nova-pro-v1:0"),
    tools=[check_vacation_balance],
    callback_handler=None,
)

a2a_server = A2AServer(agent=payroll_agent, port=9001)
a2a_server.serve()  # Publishes Agent Card at /.well-known/agent-card.json
```

## Key Strands SDK Patterns

- **`Agent(model=..., tools=[...])`** — The core pattern. Pass a model provider and tools; the agent loop handles orchestration.
- **`@tool` decorator** — Any Python function becomes an agent tool. The docstring becomes the LLM's tool description.
- **`MCPClient` as a tool provider** — Pass directly to `Agent(tools=[mcp_client])` for automatic lifecycle management.
- **`A2AAgent` for consuming** — `A2AAgent(endpoint=...)` wraps A2A protocol communication. Invoke like a regular agent.
- **`A2AServer` for publishing** — `A2AServer(agent=...)` exposes any Strands agent over A2A with Agent Card discovery.
