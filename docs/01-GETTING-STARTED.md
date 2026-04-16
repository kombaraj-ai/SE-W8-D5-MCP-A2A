# 01 — Getting Started

This guide walks you through setting up and running the Enterprise HR & Employee Operations System from scratch.

---

## Prerequisites

Before starting, ensure you have the following installed and configured on your machine.

### Software Requirements

| Requirement | Minimum Version | Purpose |
|-------------|----------------|---------|
| Python | 3.10+ | Runtime for all agents and the MCP server |
| pip | 23.0+ | Package installation |
| AWS CLI | 2.x | Credential configuration for Amazon Bedrock |
| Git | 2.x | (Optional) Version control |

### AWS Requirements

The system uses **Amazon Bedrock** as the LLM provider via the `BedrockModel` class from Strands. You need:

1. An **AWS account** with Amazon Bedrock access enabled.
2. **Model access** granted for `amazon.nova-pro-v1:0` in your target region.
3. **IAM credentials** with the `bedrock:InvokeModelWithResponseStream` and `bedrock:InvokeModel` permissions.

The required IAM policy:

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
            "Resource": "arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-pro-v1:0"
        }
    ]
}
```

---

## Installation

### Step 1: Clone or Extract the Project

```bash
# If downloaded as a zip:
unzip enterprise-hr-agents.zip
cd enterprise-hr-agents

# If using git:
git clone <repository-url>
cd enterprise-hr-agents
```

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:

| Package | Purpose |
|---------|---------|
| `strands-agents` | Core Strands SDK — `Agent`, `@tool`, `BedrockModel` |
| `strands-agents[bedrock]` | Amazon Bedrock model provider |
| `strands-agents[a2a]` | A2A protocol support — `A2AAgent`, `A2AServer` |
| `strands-agents-tools` | Community tools package |
| `mcp` | MCP Python SDK — `FastMCP`, `stdio_client` |
| `streamlit` | Frontend framework |
| `pandas` | Data manipulation for the dashboard |
| `boto3` | AWS SDK for Bedrock API calls |

### Step 4: Configure AWS Credentials

Choose one of these methods:

**Option A — Environment variables:**

```bash
export AWS_ACCESS_KEY_ID="AKIA..."
export AWS_SECRET_ACCESS_KEY="wJal..."
export AWS_REGION="us-east-1"
```

**Option B — AWS CLI profile:**

```bash
aws configure
# Enter your Access Key, Secret Key, and Region when prompted
```

**Option C — IAM Role (if running on EC2/ECS/Lambda):**

No configuration needed — the SDK picks up the role automatically.

---

## Running the System

The system consists of three components that can be started independently.

### Step 1: Start the Payroll & Leave A2A Server

Open a terminal and run:

```bash
python -m a2a_server.server
```

Expected output:

```
Starting Payroll & Leave A2A Server on http://127.0.0.1:9001
Agent Card: http://127.0.0.1:9001/.well-known/agent-card.json
```

This starts the `A2AServer` which wraps the Payroll Strands Agent and publishes its Agent Card for discovery.

### Step 2: Start the Streamlit Frontend

Open a second terminal and run:

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501` in your browser.

### Step 3: (Optional) Run the Orchestrator Agent Directly

To test the full pipeline without the UI:

```bash
python -m agents.hr_orchestrator
```

This starts the HR Orchestrator Agent, which:
1. Launches the MCP server as a subprocess via `MCPClient`
2. Connects to the Payroll A2A server at `http://127.0.0.1:9001`
3. Processes the hardcoded test query and prints the result

---

## Verifying the Setup

### Check 1: A2A Agent Card

Open your browser to:

```
http://127.0.0.1:9001/.well-known/agent-card.json
```

You should see a JSON response containing the agent's name, description, capabilities, and skills.

### Check 2: Streamlit Dashboard

Navigate to `http://localhost:8501`. You should see:

- The dark-themed HR Agent System dashboard
- Five tabs: Live Simulation, Architecture, Agent Cards, Employee Data, Implementation
- The sidebar showing system status (2 agents, 4 MCP tools, 8 employees)

### Check 3: Live Simulation

1. Click the **🚀 Live Simulation** tab
2. Enter the query: `Find a developer with Python skills and check their remaining vacation days`
3. Click **▶ Execute**
4. Watch the pipeline execute through the Strands → MCP → A2A phases
5. Verify the results table shows matched employees with vacation data

---

## Project Structure

```
enterprise-hr-agents/
├── app.py                        # Streamlit frontend (simulation + dashboard)
├── requirements.txt              # Python dependencies
├── README.md                     # Project overview
├── .streamlit/
│   └── config.toml               # Streamlit dark theme configuration
├── agents/
│   ├── __init__.py
│   └── hr_orchestrator.py        # HR Orchestrator: Agent + BedrockModel + MCPClient + A2AAgent
├── mcp_server/
│   ├── __init__.py
│   └── server.py                 # FastMCP server: @mcp.tool functions for employee data
├── a2a_server/
│   ├── __init__.py
│   └── server.py                 # Payroll Agent: Agent + BedrockModel + A2AServer
├── data/
│   ├── __init__.py
│   └── employees.py              # Mock employee database + leave records
├── static/
│   └── styles.css                # Custom CSS for the Streamlit theme
└── docs/
    ├── INDEX.md                  # This documentation index
    ├── 01-GETTING-STARTED.md     # You are here
    ├── ...                       # Additional documentation files
```

---

## Next Steps

- **[02-ARCHITECTURE.md](02-ARCHITECTURE.md)** — Understand the system design and data flow
- **[03-STRANDS-AGENT-GUIDE.md](03-STRANDS-AGENT-GUIDE.md)** — Deep dive into the Strands Agent code
- **[06-STREAMLIT-FRONTEND.md](06-STREAMLIT-FRONTEND.md)** — Customize the dashboard
