# 09 — Troubleshooting

Common issues, debugging techniques, and frequently asked questions.

---

## Installation Issues

### `pip install strands-agents` fails

**Symptom**: Installation errors or dependency conflicts.

**Solution**: Ensure Python 3.10+ is installed, and use a clean virtual environment:

```bash
python --version    # Must be 3.10+
python -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

### `ModuleNotFoundError: No module named 'strands'`

**Cause**: The virtual environment is not activated, or `strands-agents` is not installed.

**Solution**:

```bash
source .venv/bin/activate
pip install strands-agents
```

---

## AWS / Bedrock Issues

### `botocore.exceptions.NoCredentialsError`

**Cause**: AWS credentials are not configured.

**Solution**: Set environment variables or configure the AWS CLI:

```bash
export AWS_ACCESS_KEY_ID="AKIA..."
export AWS_SECRET_ACCESS_KEY="wJal..."
export AWS_REGION="us-east-1"

# Or use the CLI:
aws configure
```

### `AccessDeniedException` from Bedrock

**Cause**: Your IAM user/role doesn't have permission to invoke Bedrock models, or model access hasn't been granted in the Bedrock console.

**Solution**:

1. Go to the **Amazon Bedrock console** → **Model access** → Enable access for Claude Sonnet 4
2. Ensure your IAM policy includes `bedrock:InvokeModel` and `bedrock:InvokeModelWithResponseStream`

### `ResourceNotFoundException: Model not found`

**Cause**: The model ID is incorrect or not available in your region.

**Solution**: Verify the model ID. For cross-region inference, use the `us.` prefix:

```python
BedrockModel(model_id="amazon.nova-pro-v1:0")
```

Check available models in your region via the Bedrock console.

---

## MCP Issues

### `MCPClientInitializationError`

**Cause**: MCP tools are being used outside the connection context.

**Solution**: When using manual context management, ensure the agent is used within the `with` block:

```python
# Correct — within context
with mcp_client:
    agent = Agent(tools=mcp_client.list_tools_sync())
    agent("query")

# Incorrect — outside context
with mcp_client:
    agent = Agent(tools=mcp_client.list_tools_sync())
agent("query")    # ← Fails! Outside the 'with' block
```

**If using managed integration** (passing `mcp_client` directly to `Agent(tools=[...])`), this is handled automatically.

### `FileNotFoundError` when starting MCP server

**Cause**: The path to `mcp_server/server.py` is incorrect.

**Solution**: Ensure the path in `StdioServerParameters` is relative to the working directory:

```python
mcp_client = MCPClient(
    lambda: stdio_client(
        StdioServerParameters(
            command="python",
            args=[os.path.join(os.path.dirname(__file__), "..", "mcp_server", "server.py")],
        )
    )
)
```

Or use an absolute path.

### MCP tools not showing up in the agent

**Cause**: The MCP server failed to start or didn't register tools.

**Debug steps**:

1. Test the MCP server independently:
   ```bash
   python mcp_server/server.py
   ```
2. Check for import errors in the MCP server file
3. Verify `@mcp.tool` decorators are applied correctly

---

## A2A Issues

### `ConnectionRefusedError` when calling A2AAgent

**Cause**: The Payroll A2A server is not running.

**Solution**: Start the A2A server in a separate terminal:

```bash
python -m a2a_server.server
```

Verify it's running:

```bash
curl http://127.0.0.1:9001/.well-known/agent-card.json
```

### `TimeoutError` from A2AAgent

**Cause**: The A2A server is taking too long to respond (default timeout: 300 seconds).

**Solution**: Increase the timeout:

```python
payroll_a2a_agent = A2AAgent(
    endpoint="http://127.0.0.1:9001",
    timeout=600,    # 10 minutes
)
```

### Agent Card returns empty skills

**Cause**: The Strands Agent has no tools registered.

**Solution**: Verify the agent has tools:

```python
payroll_agent = Agent(
    model=bedrock_model,
    tools=[check_vacation_balance, submit_leave_request],    # ← Must not be empty
    callback_handler=None,
)
```

---

## Streamlit Issues

### `ModuleNotFoundError` when running `streamlit run app.py`

**Cause**: Dependencies not installed or wrong directory.

**Solution**:

```bash
cd enterprise-hr-agents    # Must be in project root
pip install -r requirements.txt
streamlit run app.py
```

### Custom CSS not loading

**Cause**: The `static/styles.css` file path is relative to the app location.

**Solution**: The app uses `os.path.dirname(__file__)` to resolve the path. Make sure you run `streamlit run app.py` from the project root.

### Simulation shows no results

**Cause**: The query doesn't contain a recognized skill keyword.

**Solution**: Use a query that includes a skill name (Python, AWS, React, etc.) and/or a leave keyword (vacation, leave, remaining, etc.).

---

## Debugging Techniques

### Enable Strands Debug Logging

```python
import logging
logging.basicConfig(level=logging.DEBUG)

# Or set the environment variable:
# export STRANDS_LOG_LEVEL=DEBUG
```

### Inspect BedrockModel Config

```python
agent = create_hr_orchestrator()
print(agent.model.config)
# {'model_id': 'amazon.nova-pro-v1:0', ...}
```

### Test MCP Tools Directly

```python
from mcp_server.server import mcp

# List registered tools
for tool_name in mcp._tools:
    print(tool_name)
```

### Test A2A Agent Card

```bash
curl -s http://127.0.0.1:9001/.well-known/agent-card.json | python -m json.tool
```

### Check Tool Call History

After running an agent, inspect the conversation messages:

```python
result = agent("Find Python devs")
for msg in agent.messages:
    print(msg["role"], "→", msg.get("content", [{}])[0].get("type", "text"))
```

---

## FAQ

**Q: Can I use a model other than Claude Sonnet?**  
A: Yes. Change the `model_id` in `BedrockModel`, or switch to a different provider like OpenAI, Google, or Ollama. See the [Model Providers docs](https://strandsagents.com/docs/user-guide/concepts/model-providers/).

**Q: Does the Streamlit simulation call real AWS APIs?**  
A: No. The simulation tab runs locally with mock data. Only the direct agent invocation (`python -m agents.hr_orchestrator`) calls Bedrock.

**Q: Can the MCP server and A2A server run on different machines?**  
A: Yes. Switch the MCP transport from stdio to HTTP, and update the A2AAgent endpoint URL to the remote host.

**Q: How do I add a third agent (e.g., Recruitment)?**  
A: See [05-A2A-PROTOCOL-GUIDE.md](05-A2A-PROTOCOL-GUIDE.md) → "Adding a New A2A Agent" section.

**Q: Is the A2A protocol compatible with non-Strands agents?**  
A: Yes. A2A is an open standard. Any agent that implements the A2A spec (Agent Card + JSON-RPC) can communicate with Strands A2A agents.

**Q: How do I connect to a real database?**  
A: Replace the mock data in `data/employees.py` with database queries. See [04-MCP-SERVER-GUIDE.md](04-MCP-SERVER-GUIDE.md) → "Replacing Mock Data with a Database" section.
