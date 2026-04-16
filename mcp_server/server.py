"""
mcp_server/server.py
--------------------
MCP Server for HR Employee Tools — built with the official MCP Python SDK.

This server exposes standardized tools that Strands agents can invoke
via the MCPClient integration. In production, the data layer would
connect to PostgreSQL / DynamoDB.

Reference: https://strandsagents.com/docs/user-guide/concepts/tools/mcp-tools/
SDK:       https://modelcontextprotocol.io

Run standalone (stdio transport):
    python -m mcp_server.server
"""

import sys
import os

# Ensure project root is importable
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server import FastMCP
from data.employees import EMPLOYEES, LEAVE_RECORDS

# ── Create the MCP Server ────────────────────────────────────────────
mcp = FastMCP("hr-employee-tools")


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


@mcp.tool(description="Retrieve full employee records by their IDs.")
def get_employee_records(employee_ids: list[str]) -> dict:
    """Return complete employee records for a list of IDs."""
    records = [emp for emp in EMPLOYEES if emp["id"] in employee_ids]
    return {"employees": records, "count": len(records)}


@mcp.tool(description="Get all available skills across the organization.")
def list_all_skills() -> list[str]:
    """Return a deduplicated, sorted list of all skills in the database."""
    all_skills = set()
    for emp in EMPLOYEES:
        all_skills.update(emp["skills"])
    return sorted(all_skills)


@mcp.tool(description="Get employee count per department.")
def get_department_stats() -> dict:
    """Return headcount statistics grouped by department."""
    stats: dict[str, int] = {}
    for emp in EMPLOYEES:
        dept = emp["department"]
        stats[dept] = stats.get(dept, 0) + 1
    return stats


# ── Run as standalone MCP server (stdio transport) ───────────────────
if __name__ == "__main__":
    mcp.run(transport="stdio")
