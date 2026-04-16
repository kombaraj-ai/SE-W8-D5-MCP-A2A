"""
data/employees.py
-----------------
Mock employee database used by the MCP Server tools.
In production, replace with actual PostgreSQL / DynamoDB queries.
"""

EMPLOYEES = [
    {"id": "EMP-001", "name": "Anika Sharma", "role": "Senior Developer", "department": "Engineering",
     "skills": ["Python", "AWS", "React", "Docker"], "email": "anika.sharma@company.com",
     "hire_date": "2021-03-15", "location": "Bangalore"},
    {"id": "EMP-002", "name": "Marcus Chen", "role": "ML Engineer", "department": "AI/ML",
     "skills": ["Python", "TensorFlow", "Kubernetes", "Go"], "email": "marcus.chen@company.com",
     "hire_date": "2020-07-22", "location": "San Francisco"},
    {"id": "EMP-003", "name": "Priya Patel", "role": "Backend Developer", "department": "Engineering",
     "skills": ["Python", "Java", "PostgreSQL", "Redis"], "email": "priya.patel@company.com",
     "hire_date": "2019-11-01", "location": "Mumbai"},
    {"id": "EMP-004", "name": "James Wilson", "role": "DevOps Engineer", "department": "Infrastructure",
     "skills": ["Python", "Terraform", "CI/CD", "AWS"], "email": "james.wilson@company.com",
     "hire_date": "2022-01-10", "location": "London"},
    {"id": "EMP-005", "name": "Sofia Rodriguez", "role": "Full Stack Developer", "department": "Product",
     "skills": ["Python", "TypeScript", "React", "Node.js"], "email": "sofia.rodriguez@company.com",
     "hire_date": "2023-05-08", "location": "Madrid"},
    {"id": "EMP-006", "name": "David Kim", "role": "Data Engineer", "department": "Data Platform",
     "skills": ["Python", "Spark", "Airflow", "SQL"], "email": "david.kim@company.com",
     "hire_date": "2021-09-14", "location": "Seoul"},
    {"id": "EMP-007", "name": "Laura Fischer", "role": "Frontend Developer", "department": "Product",
     "skills": ["TypeScript", "React", "CSS", "Figma"], "email": "laura.fischer@company.com",
     "hire_date": "2022-06-20", "location": "Berlin"},
    {"id": "EMP-008", "name": "Raj Mehta", "role": "Security Engineer", "department": "InfoSec",
     "skills": ["Python", "Go", "AWS", "Penetration Testing"], "email": "raj.mehta@company.com",
     "hire_date": "2020-02-28", "location": "Hyderabad"},
]

LEAVE_RECORDS = {
    "EMP-001": {"total_days": 22, "used_days": 4, "sick_days_used": 1, "pending_requests": 0},
    "EMP-002": {"total_days": 25, "used_days": 8, "sick_days_used": 2, "pending_requests": 1},
    "EMP-003": {"total_days": 28, "used_days": 3, "sick_days_used": 0, "pending_requests": 0},
    "EMP-004": {"total_days": 22, "used_days": 10, "sick_days_used": 3, "pending_requests": 2},
    "EMP-005": {"total_days": 20, "used_days": 2, "sick_days_used": 0, "pending_requests": 0},
    "EMP-006": {"total_days": 22, "used_days": 7, "sick_days_used": 1, "pending_requests": 0},
    "EMP-007": {"total_days": 20, "used_days": 5, "sick_days_used": 2, "pending_requests": 1},
    "EMP-008": {"total_days": 25, "used_days": 12, "sick_days_used": 4, "pending_requests": 0},
}
