"""
agents/hr_orchestrator.py
-------------------------
HR Orchestrator Agent — built with Strands Agents SDK.

This is the central agent that:
  1. Uses BedrockModel as the LLM provider (Claude on Amazon Bedrock)
  2. Connects to an MCP Server via MCPClient for employee database tools
  3. Delegates leave-related tasks to the Payroll Agent via A2AAgent (A2A protocol)
  4. Uses @tool-decorated local functions for orchestration logic

Reference: https://strandsagents.com/
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands.tools.mcp import MCPClient
from strands.agent.a2a_agent import A2AAgent
from mcp import stdio_client, StdioServerParameters


# ═══════════════════════════════════════════════════════════════════════
# 1. BEDROCK MODEL — LLM provider via Amazon Bedrock
# ═══════════════════════════════════════════════════════════════════════

bedrock_model = BedrockModel(
    model_id="amazon.nova-pro-v1:0",
    region_name="us-east-1",
    temperature=0.2,
    max_tokens=4096,
)


# ═══════════════════════════════════════════════════════════════════════
# 2. MCP CLIENT — connects to the HR MCP Server for employee tools
# ═══════════════════════════════════════════════════════════════════════
#
# The MCPClient wraps the MCP protocol and exposes tools like
# get_skills(), get_employee_records() to the Strands agent.
# Uses stdio transport to launch the MCP server as a subprocess.

mcp_client = MCPClient(
    lambda: stdio_client(
        StdioServerParameters(
            command="python",
            args=[os.path.join(os.path.dirname(__file__), "..", "mcp_server", "server.py")],
        )
    )
)


# ═══════════════════════════════════════════════════════════════════════
# 3. A2A AGENT — connects to the Payroll & Leave Agent via A2A protocol
# ═══════════════════════════════════════════════════════════════════════
#
# The A2AAgent discovers the remote agent's capabilities via its
# Agent Card (served at /.well-known/agent-card.json) and sends
# tasks using the A2A JSON-RPC protocol.

payroll_a2a_agent = A2AAgent(
    endpoint="http://127.0.0.1:9001",
    name="payroll_leave_agent",
)


# ═══════════════════════════════════════════════════════════════════════
# 4. LOCAL TOOLS — @tool decorated functions for the orchestrator
# ═══════════════════════════════════════════════════════════════════════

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


# ═══════════════════════════════════════════════════════════════════════
# 5. ORCHESTRATOR AGENT — puts it all together
# ═══════════════════════════════════════════════════════════════════════

def create_hr_orchestrator() -> Agent:
    """Create the HR Orchestrator Agent with MCP tools + A2A delegation.

    The agent receives:
    - MCP tools (get_skills, get_employee_records, etc.) from the mcp_client
    - Local @tool functions (delegate_to_payroll) for A2A delegation
    - BedrockModel as the LLM provider

    Returns:
        A configured Strands Agent ready to handle HR queries.
    """

    hr_agent = Agent(
        model=bedrock_model,
        tools=[
            mcp_client,           # ← MCP tools are loaded automatically
            delegate_to_payroll,  # ← A2A delegation via @tool
        ],
        system_prompt="""You are an HR Operations Agent — a central orchestrator for
employee-related queries in the organization.

## Your Capabilities

### Employee Data (via MCP tools)
- **get_skills(skill)**: Search employees by a specific skill
- **get_employee_records(employee_ids)**: Get full employee profiles
- **list_all_skills()**: List all available skills in the org
- **get_department_stats()**: Get headcount by department

### Leave Management (via A2A — Payroll Agent)
- **delegate_to_payroll(request)**: For vacation balances, leave requests,
  or org-wide leave statistics, delegate to the Payroll & Leave Agent.

## Workflow
1. Parse the user's request to identify what data is needed.
2. Use MCP tools to search/retrieve employee data.
3. If the request involves vacation, leave, or PTO — use delegate_to_payroll
   to send the request to the Payroll Agent via A2A.
4. Synthesize all results into a clear, structured response.

Always use tools to look up data. Never fabricate employee information.""",
    )

    return hr_agent


# ═══════════════════════════════════════════════════════════════════════
# 6. RUN — direct invocation example
# ═══════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    # The MCP client context is managed automatically when passed
    # directly to the Agent constructor (managed integration).
    agent = create_hr_orchestrator()

    response = agent(
        "Find a developer with Python skills and check their remaining vacation days"
    )
    print(response)
