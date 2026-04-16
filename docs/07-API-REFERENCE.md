# 07 — API Reference

Complete reference for all tools, functions, data models, and configurations in the project.

---

## MCP Server Tools

**File**: `mcp_server/server.py`  
**Server name**: `hr-employee-tools`  
**Transport**: stdio

### get_skills

Search employees by a specific skill.

```
Name:        get_skills
Parameters:  skill (str) — The skill to search for, case-insensitive
Returns:     list[dict] — List of matching employee profiles
```

**Return schema per employee:**

```json
{
    "id": "EMP-001",
    "name": "Anika Sharma",
    "role": "Senior Developer",
    "department": "Engineering",
    "skills": ["Python", "AWS", "React", "Docker"],
    "location": "Bangalore"
}
```

**Example**: `get_skills("Python")` → returns 7 employees

---

### get_employee_records

Retrieve full employee records by their IDs.

```
Name:        get_employee_records
Parameters:  employee_ids (list[str]) — List of employee IDs
Returns:     dict — { "employees": [...], "count": int }
```

**Return schema:**

```json
{
    "employees": [
        {
            "id": "EMP-001",
            "name": "Anika Sharma",
            "role": "Senior Developer",
            "department": "Engineering",
            "skills": ["Python", "AWS", "React", "Docker"],
            "email": "anika.sharma@company.com",
            "hire_date": "2021-03-15",
            "location": "Bangalore"
        }
    ],
    "count": 1
}
```

---

### list_all_skills

List all unique skills across the organization.

```
Name:        list_all_skills
Parameters:  (none)
Returns:     list[str] — Sorted, deduplicated skill names
```

**Example output**: `["AWS", "Airflow", "CI/CD", "CSS", "Docker", "Figma", ...]`

---

### get_department_stats

Get employee count per department.

```
Name:        get_department_stats
Parameters:  (none)
Returns:     dict — { department_name: count }
```

**Example output**:

```json
{
    "Engineering": 2,
    "AI/ML": 1,
    "Infrastructure": 1,
    "Product": 2,
    "Data Platform": 1,
    "InfoSec": 1
}
```

---

## A2A Payroll Agent Tools

**File**: `a2a_server/server.py`  
**Agent name**: Payroll & Leave Agent  
**Endpoint**: `http://127.0.0.1:9001`

### check_vacation_balance

Check remaining vacation days for employees.

```
Name:        check_vacation_balance
Parameters:  employee_ids (list[str]) — Employee IDs to look up
Returns:     dict — { "vacation_balances": {...}, "checked_at": str }
```

**Return schema per employee:**

```json
{
    "EMP-001": {
        "total_days": 22,
        "used_days": 4,
        "remaining_days": 18,
        "sick_days_used": 1,
        "pending_requests": 0
    }
}
```

If an employee ID is not found, returns `{"error": "No leave record found for EMP-XXX"}`.

---

### submit_leave_request

Submit a new leave request for an employee.

```
Name:        submit_leave_request
Parameters:  employee_id (str), days (int), reason (str)
Returns:     dict — Confirmation or rejection
```

**Success response:**

```json
{
    "request_id": "LR-A1B2C3",
    "employee_id": "EMP-001",
    "days_requested": 3,
    "reason": "Family vacation",
    "status": "submitted",
    "message": "Leave request submitted for manager approval."
}
```

**Rejection response** (insufficient balance):

```json
{
    "status": "rejected",
    "reason": "Requested 20 days but only 18 remaining."
}
```

---

### get_leave_summary

Get organization-wide leave utilization summary.

```
Name:        get_leave_summary
Parameters:  (none)
Returns:     dict — Aggregate leave statistics
```

**Response:**

```json
{
    "employee_count": 8,
    "total_days_allocated": 184,
    "total_days_used": 51,
    "total_days_remaining": 133,
    "total_sick_days": 13,
    "total_pending_requests": 4,
    "avg_utilization_pct": 27.7
}
```

---

## Orchestrator Tools

**File**: `agents/hr_orchestrator.py`

### delegate_to_payroll

Local `@tool` function that wraps the A2AAgent call to the Payroll server.

```
Name:        delegate_to_payroll
Parameters:  request (str) — Natural language request for the Payroll Agent
Returns:     str — The Payroll Agent's text response
```

This tool is what the LLM calls when it determines a query involves vacation, leave, or PTO. Internally, it invokes `payroll_a2a_agent(request)` and extracts the text response.

---

## Data Models

### EMPLOYEES

**File**: `data/employees.py`  
**Type**: `list[dict]`  
**Count**: 8 records

| Field | Type | Example |
|-------|------|---------|
| `id` | `str` | `"EMP-001"` |
| `name` | `str` | `"Anika Sharma"` |
| `role` | `str` | `"Senior Developer"` |
| `department` | `str` | `"Engineering"` |
| `skills` | `list[str]` | `["Python", "AWS", "React", "Docker"]` |
| `email` | `str` | `"anika.sharma@company.com"` |
| `hire_date` | `str` | `"2021-03-15"` (ISO 8601) |
| `location` | `str` | `"Bangalore"` |

### LEAVE_RECORDS

**File**: `data/employees.py`  
**Type**: `dict[str, dict]`  
**Keys**: Employee IDs (`"EMP-001"` through `"EMP-008"`)

| Field | Type | Description |
|-------|------|-------------|
| `total_days` | `int` | Annual leave allocation |
| `used_days` | `int` | Days already taken |
| `sick_days_used` | `int` | Sick days consumed |
| `pending_requests` | `int` | Unprocessed leave requests |

Derived field: `remaining_days = total_days - used_days`

---

## Configuration

### BedrockModel Config

| Parameter | Value Used | Notes |
|-----------|-----------|-------|
| `model_id` | `amazon.nova-pro-v1:0` | Cross-region inference prefix |
| `region_name` | `us-east-1` | AWS region |
| `temperature` | `0.2` (Orchestrator), `0.1` (Payroll) | Lower = more deterministic |
| `max_tokens` | `4096` (Orchestrator) | Maximum response length |

### A2AServer Config

| Parameter | Value | Notes |
|-----------|-------|-------|
| `host` | `127.0.0.1` | Localhost only |
| `port` | `9001` | Payroll Agent port |
| `version` | `1.0.0` | Shown in Agent Card |

### MCPClient Config

| Parameter | Value | Notes |
|-----------|-------|-------|
| `command` | `python` | Python interpreter |
| `args` | `["mcp_server/server.py"]` | Path to the FastMCP server |
| Transport | stdio | Default for local servers |

### Streamlit Config (`.streamlit/config.toml`)

| Setting | Value |
|---------|-------|
| `primaryColor` | `#00b894` |
| `backgroundColor` | `#0a0b0f` |
| `secondaryBackgroundColor` | `#12131a` |
| `textColor` | `#e4e5ed` |
