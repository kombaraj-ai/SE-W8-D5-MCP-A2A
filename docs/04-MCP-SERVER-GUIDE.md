# 04 — MCP Server Guide

This document covers the MCP (Model Context Protocol) Server implementation — how tools are defined with `FastMCP`, how the `MCPClient` consumes them, and how to extend the server with new tools.

> **Official Docs**: [strandsagents.com/docs/user-guide/concepts/tools/mcp-tools](https://strandsagents.com/docs/user-guide/concepts/tools/mcp-tools/)  
> **MCP Spec**: [modelcontextprotocol.io](https://modelcontextprotocol.io)

---

## What is MCP?

The Model Context Protocol is an open standard that defines how applications provide tools, data, and context to LLMs. In this project, MCP is the bridge between the Strands Agent and the employee database.

```
Strands Agent  ──MCPClient──►  FastMCP Server  ──►  Employee Data
                  (stdio)       @mcp.tool             EMPLOYEES[]
```

MCP provides two key benefits:
1. **Standardized tool interface** — any MCP-compatible client can use these tools
2. **Decoupled data access** — the agent doesn't need to know how data is stored

---

## Server Implementation

### Creating the Server

The server is built with `FastMCP` from the MCP Python SDK:

```python
from mcp.server import FastMCP

mcp = FastMCP("hr-employee-tools")
```

The string `"hr-employee-tools"` is the server name used for identification during MCP handshake.

### Defining Tools with @mcp.tool

Each tool is a Python function decorated with `@mcp.tool`:

```python
@mcp.tool(description="Search employees by a specific skill. Returns matching employee profiles.")
def get_skills(skill: str) -> list[dict]:
    """Search employees who possess a given skill (case-insensitive)."""
    skill_lower = skill.lower()
    return [
        {
            "id": emp["id"],
            "name": emp["name"],
            "role": emp["role"],
            "department": emp["department"],
            "skills": emp["skills"],
            "location": emp["location"],
        }
        for emp in EMPLOYEES
        if any(s.lower() == skill_lower for s in emp["skills"])
    ]
```

**How it works**: The `description` parameter and the function's type hints are used to generate the MCP tool schema. When an agent calls this tool, the MCP server deserializes the arguments, executes the function, and returns the result.

### Complete Tool Catalog

| Tool | Parameters | Returns | Description |
|------|-----------|---------|-------------|
| `get_skills` | `skill: str` | `list[dict]` | Employees matching a skill |
| `get_employee_records` | `employee_ids: list[str]` | `dict` with `employees` list and `count` | Full employee records by ID |
| `list_all_skills` | (none) | `list[str]` | All unique skills in the database |
| `get_department_stats` | (none) | `dict` | Employee count per department |

### Running the Server

```python
if __name__ == "__main__":
    mcp.run(transport="stdio")
```

The server runs with **stdio transport** — it reads from stdin and writes to stdout. This is the standard pattern for MCP servers consumed by local clients.

---

## Client Integration

### MCPClient in the Orchestrator

The HR Orchestrator connects to the MCP server using `MCPClient`:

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

The `lambda` wrapper is required because `MCPClient` needs a factory function that creates a new connection context each time.

### Passing to the Agent

```python
agent = Agent(
    model=bedrock_model,
    tools=[mcp_client],    # Tools are discovered automatically
)
```

When the agent starts, it:
1. Launches `python mcp_server/server.py` as a subprocess
2. Performs the MCP handshake
3. Calls `list_tools()` to discover available tools
4. Makes all discovered tools available to the LLM

### Tool Filtering (Optional)

If you want to restrict which MCP tools are available:

```python
import re

mcp_client = MCPClient(
    lambda: stdio_client(StdioServerParameters(command="python", args=["mcp_server/server.py"])),
    tool_filters={"allowed": ["get_skills", "get_employee_records"]},
)
```

Or use regex patterns:

```python
mcp_client = MCPClient(
    lambda: stdio_client(StdioServerParameters(command="python", args=["mcp_server/server.py"])),
    tool_filters={"allowed": [re.compile(r"^get_.*")]},
)
```

### Tool Name Prefixing (Optional)

To avoid name collisions when using multiple MCP servers:

```python
mcp_client = MCPClient(
    lambda: stdio_client(StdioServerParameters(command="python", args=["mcp_server/server.py"])),
    prefix="hr",    # Tools become: hr_get_skills, hr_get_employee_records, etc.
)
```

---

## Adding New Tools

### Step 1: Define the function

Add a new `@mcp.tool` function in `mcp_server/server.py`:

```python
@mcp.tool(description="Search employees by department name.")
def get_employees_by_department(department: str) -> list[dict]:
    """Find all employees in a specific department."""
    return [
        {"id": emp["id"], "name": emp["name"], "role": emp["role"]}
        for emp in EMPLOYEES
        if emp["department"].lower() == department.lower()
    ]
```

### Step 2: No agent changes needed

Because the agent uses `MCPClient` with managed integration, new tools are discovered automatically on the next run. The agent's system prompt should mention the new tool so the LLM knows when to use it.

### Step 3: Update the system prompt

In `agents/hr_orchestrator.py`, add the new tool to the system prompt:

```python
system_prompt="""...
### Employee Data (via MCP tools)
- **get_skills(skill)**: Search employees by a specific skill
- **get_employee_records(employee_ids)**: Get full employee profiles
- **get_employees_by_department(department)**: Find employees by department  ← NEW
..."""
```

---

## Production Considerations

### Replacing Mock Data with a Database

```python
import psycopg2

@mcp.tool(description="Search employees by skill in the database.")
def get_skills(skill: str) -> list[dict]:
    """Search employees by skill using PostgreSQL."""
    conn = psycopg2.connect(dsn=os.environ["HR_DATABASE_URL"])
    cur = conn.cursor()
    cur.execute(
        "SELECT id, name, role, department, skills FROM employees WHERE %s = ANY(skills)",
        (skill,),
    )
    results = cur.fetchall()
    conn.close()
    return [{"id": r[0], "name": r[1], "role": r[2], "department": r[3], "skills": r[4]} for r in results]
```

### Switching to HTTP Transport

For remote deployment, switch from stdio to HTTP:

```python
# Server
mcp.run(transport="sse")  # or use Streamable HTTP

# Client
from mcp.client.streamable_http import streamablehttp_client

mcp_client = MCPClient(
    lambda: streamablehttp_client("http://mcp-server.internal:8000/mcp")
)
```

### Multiple MCP Servers

Combine tools from multiple servers:

```python
hr_mcp = MCPClient(lambda: stdio_client(StdioServerParameters(command="python", args=["hr_server.py"])), prefix="hr")
finance_mcp = MCPClient(lambda: stdio_client(StdioServerParameters(command="python", args=["finance_server.py"])), prefix="fin")

agent = Agent(model=bedrock_model, tools=[hr_mcp, finance_mcp])
```
