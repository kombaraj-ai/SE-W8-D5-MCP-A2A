# 08 — Deployment Guide

This document covers deploying the Enterprise HR Agent System to production environments on AWS.

> **Official Docs**: [strandsagents.com/docs/user-guide/deploy](https://strandsagents.com/docs/user-guide/deploy/operating-agents-in-production/)

---

## Deployment Architecture

In production, each component runs as an independent service:

```
                    ┌──────────────┐
                    │  Streamlit   │
                    │  (Fargate)   │
                    └──────┬───────┘
                           │
              ┌────────────┴────────────┐
              │                         │
    ┌─────────▼──────────┐   ┌─────────▼──────────┐
    │  HR Orchestrator   │   │  Payroll A2A Agent  │
    │  (Lambda / ECS)    │   │  (Lambda / ECS)     │
    └─────────┬──────────┘   └────────────────────┘
              │
    ┌─────────▼──────────┐
    │  MCP Server         │
    │  (HTTP transport)   │
    └─────────┬──────────┘
              │
    ┌─────────▼──────────┐
    │  PostgreSQL / RDS   │
    └────────────────────┘
```

---

## Option 1: Docker

### Dockerfile for the Payroll A2A Server

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 9001
CMD ["python", "-m", "a2a_server.server"]
```

### Dockerfile for the Streamlit App

```dockerfile
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

### Docker Compose

```yaml
version: "3.8"
services:
  payroll-agent:
    build: .
    command: python -m a2a_server.server
    ports:
      - "9001:9001"
    environment:
      - AWS_ACCESS_KEY_ID
      - AWS_SECRET_ACCESS_KEY
      - AWS_REGION=us-east-1

  streamlit:
    build: .
    command: streamlit run app.py --server.port=8501 --server.address=0.0.0.0
    ports:
      - "8501:8501"
    depends_on:
      - payroll-agent
```

```bash
docker-compose up --build
```

---

## Option 2: AWS Lambda

Strands supports AWS Lambda deployment natively.

### Payroll Agent on Lambda

```python
# lambda_handler.py
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from data.employees import LEAVE_RECORDS

@tool
def check_vacation_balance(employee_ids: list[str]) -> dict:
    """Check remaining vacation days."""
    # ... tool implementation ...

bedrock_model = BedrockModel(
    model_id="amazon.nova-pro-v1:0",
    region_name="us-east-1",
)

agent = Agent(
    model=bedrock_model,
    tools=[check_vacation_balance],
    system_prompt="You are a Payroll Agent...",
    callback_handler=None,
)

def handler(event, context):
    query = event.get("query", "")
    result = agent(query)
    return {
        "statusCode": 200,
        "body": str(result.message),
    }
```

### IAM Role for Lambda

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel",
                "bedrock:InvokeModelWithResponseStream"
            ],
            "Resource": "arn:aws:bedrock:us-east-1::foundation-model/*"
        }
    ]
}
```

---

## Option 3: AWS Fargate (ECS)

### Task Definition

```json
{
    "family": "payroll-agent",
    "networkMode": "awsvpc",
    "containerDefinitions": [
        {
            "name": "payroll-agent",
            "image": "<ecr-repo>/payroll-agent:latest",
            "portMappings": [{ "containerPort": 9001, "protocol": "tcp" }],
            "environment": [
                { "name": "AWS_REGION", "value": "us-east-1" }
            ],
            "logConfiguration": {
                "logDriver": "awslogs",
                "options": {
                    "awslogs-group": "/ecs/payroll-agent",
                    "awslogs-region": "us-east-1",
                    "awslogs-stream-prefix": "ecs"
                }
            }
        }
    ],
    "requiresCompatibilities": ["FARGATE"],
    "cpu": "512",
    "memory": "1024",
    "taskRoleArn": "arn:aws:iam::role/PayrollAgentRole"
}
```

---

## Option 4: Amazon Bedrock AgentCore

Strands agents can be deployed directly to Amazon Bedrock AgentCore for fully managed hosting.

```bash
pip install strands-agents[agentcore]
```

See the [AgentCore deployment docs](https://strandsagents.com/docs/user-guide/deploy/deploy_to_bedrock_agentcore/) for details.

---

## Production Checklist

### MCP Server

- [ ] Switch from stdio to HTTP/SSE transport for remote access
- [ ] Replace mock data with database connections (RDS PostgreSQL)
- [ ] Add connection pooling (e.g., `psycopg2.pool`)
- [ ] Add input validation and error handling in tool functions
- [ ] Set up health check endpoint

### A2A Server

- [ ] Deploy behind an Application Load Balancer
- [ ] Configure `http_url` parameter for external access
- [ ] Enable authentication on the Agent Card endpoint
- [ ] Set up HTTPS with ACM certificate
- [ ] Configure `task_store` for persistent task state (DynamoDB)

### Orchestrator Agent

- [ ] Switch MCPClient from stdio to HTTP transport
- [ ] Update A2AAgent endpoint to production URL
- [ ] Add retry logic for transient failures
- [ ] Enable OpenTelemetry tracing (`trace_attributes`)

### General

- [ ] Use IAM roles instead of access keys
- [ ] Enable CloudWatch logging
- [ ] Set up alarms for error rates and latency
- [ ] Configure VPC endpoints for Bedrock
- [ ] Load test with expected query volume

---

## Observability

Strands supports OpenTelemetry natively:

```python
agent = Agent(
    model=bedrock_model,
    tools=[...],
    trace_attributes={
        "service": "hr-orchestrator",
        "env": "production",
    },
)
```

This emits traces for every tool call, model invocation, and token count — viewable in AWS X-Ray, Datadog, or any OTLP-compatible backend.

See [Observability docs](https://strandsagents.com/docs/user-guide/observability-evaluation/observability/) for setup details.
