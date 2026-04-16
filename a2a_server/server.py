"""
a2a_server/server.py
--------------------
A2A Payroll & Leave Agent — built with Strands Agents' native A2A support.

This module creates a Strands Agent with leave-management tools, then
wraps it in a Strands A2AServer so peer agents can discover it via its
Agent Card and delegate tasks to it over the A2A protocol.

Reference: https://strandsagents.com/docs/user-guide/concepts/multi-agent/agent-to-agent/

Run standalone:
    python -m a2a_server.server
"""

import sys
import os
import uuid
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands.multiagent.a2a import A2AServer

from data.employees import LEAVE_RECORDS


# ── Payroll & Leave tools (exposed via the Strands @tool decorator) ──

@tool
def check_vacation_balance(employee_ids: list[str]) -> dict:
    """Check remaining vacation days for a list of employee IDs.

    Args:
        employee_ids: List of employee IDs to look up (e.g. ["EMP-001", "EMP-002"]).

    Returns:
        Dictionary mapping each employee ID to their leave balance.
    """
    balances = {}
    for emp_id in employee_ids:
        if emp_id in LEAVE_RECORDS:
            rec = LEAVE_RECORDS[emp_id]
            balances[emp_id] = {
                "total_days": rec["total_days"],
                "used_days": rec["used_days"],
                "remaining_days": rec["total_days"] - rec["used_days"],
                "sick_days_used": rec["sick_days_used"],
                "pending_requests": rec["pending_requests"],
            }
        else:
            balances[emp_id] = {"error": f"No leave record found for {emp_id}"}
    return {
        "vacation_balances": balances,
        "checked_at": datetime.utcnow().isoformat(),
    }


@tool
def submit_leave_request(employee_id: str, days: int, reason: str) -> dict:
    """Submit a new leave request for an employee.

    Args:
        employee_id: The employee ID (e.g. "EMP-001").
        days: Number of leave days requested.
        reason: Reason for the leave request.

    Returns:
        Confirmation with the request ID and status.
    """
    if employee_id not in LEAVE_RECORDS:
        return {"error": f"Employee {employee_id} not found in leave system."}

    rec = LEAVE_RECORDS[employee_id]
    remaining = rec["total_days"] - rec["used_days"]

    if days > remaining:
        return {
            "status": "rejected",
            "reason": f"Requested {days} days but only {remaining} remaining.",
        }

    return {
        "request_id": f"LR-{uuid.uuid4().hex[:6].upper()}",
        "employee_id": employee_id,
        "days_requested": days,
        "reason": reason,
        "status": "submitted",
        "message": "Leave request submitted for manager approval.",
    }


@tool
def get_leave_summary() -> dict:
    """Get an organization-wide leave utilization summary.

    Returns:
        Aggregate statistics about leave usage across all employees.
    """
    total_allocated = sum(r["total_days"] for r in LEAVE_RECORDS.values())
    total_used = sum(r["used_days"] for r in LEAVE_RECORDS.values())
    total_sick = sum(r["sick_days_used"] for r in LEAVE_RECORDS.values())
    total_pending = sum(r["pending_requests"] for r in LEAVE_RECORDS.values())

    return {
        "employee_count": len(LEAVE_RECORDS),
        "total_days_allocated": total_allocated,
        "total_days_used": total_used,
        "total_days_remaining": total_allocated - total_used,
        "total_sick_days": total_sick,
        "total_pending_requests": total_pending,
        "avg_utilization_pct": round((total_used / total_allocated) * 100, 1),
    }


# ── Build the Strands Agent ─────────────────────────────────────────

def create_payroll_agent() -> Agent:
    """Create the Payroll & Leave Strands Agent with Bedrock model."""

    # Use Amazon Bedrock with Claude Sonnet as the model provider
    bedrock_model = BedrockModel(
        model_id="amazon.nova-pro-v1:0",
        region_name="us-east-1",
        temperature=0.1,
    )

    payroll_agent = Agent(
        model=bedrock_model,
        name="Payroll & Leave Agent",
        description=(
            "Specialized agent for vacation balance lookups, "
            "leave request processing, and payroll calculations. "
            "Handles all leave-management operations."
        ),
        tools=[
            check_vacation_balance,
            submit_leave_request,
            get_leave_summary,
        ],
        system_prompt="""You are a Payroll & Leave Management Agent.

Your responsibilities:
- Check vacation/leave balances for employees when asked
- Process leave requests and validate against remaining balances
- Provide organization-wide leave utilization summaries

Always use the provided tools to look up data — never make up numbers.
Return structured, clear responses with the relevant data.""",
        callback_handler=None,  # Required for A2A server usage
    )

    return payroll_agent


# ── Wrap in A2A Server ───────────────────────────────────────────────

def create_payroll_a2a_server(host: str = "127.0.0.1", port: int = 9001) -> A2AServer:
    """Create a Strands A2AServer wrapping the Payroll Agent.

    The server:
    - Publishes an Agent Card at /.well-known/agent-card.json
    - Accepts JSON-RPC tasks from peer agents via A2A protocol
    - Supports streaming responses by default
    """
    agent = create_payroll_agent()

    a2a_server = A2AServer(
        agent=agent,
        host=host,
        port=port,
        version="1.0.0",
    )

    return a2a_server


# ── Run standalone ───────────────────────────────────────────────────
if __name__ == "__main__":
    import logging
    logging.basicConfig(level=logging.INFO)

    server = create_payroll_a2a_server()
    print("Starting Payroll & Leave A2A Server on http://127.0.0.1:9001")
    print("Agent Card: http://127.0.0.1:9001/.well-known/agent-card.json")
    server.serve()
