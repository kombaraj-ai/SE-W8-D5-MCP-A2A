# 06 — Streamlit Frontend Guide

This document covers the Streamlit dashboard — its five tabs, the simulation engine, theming, and how to customize or extend the UI.

---

## Overview

The frontend (`app.py`) is a single-file Streamlit application that serves as a visual interface for the multi-agent system. It includes a mock simulation engine that demonstrates the Strands → MCP → A2A pipeline without requiring live AWS credentials.

**URL**: `http://localhost:8501` (default Streamlit port)

---

## Tab Structure

| Tab | Icon | Purpose |
|-----|------|---------|
| Live Simulation | 🚀 | Execute queries and watch the pipeline run step-by-step |
| Architecture | 🏗️ | SVG diagram + expandable execution flow |
| Agent Cards | 🤖 | A2A Agent Card display with raw JSON |
| Employee Data | 📊 | Filterable employee table with leave data |
| Implementation | 💻 | Tabbed code viewer showing real Strands SDK code |

---

## Live Simulation Engine

The simulation tab runs a **local mock** of the agent pipeline. It does not call Bedrock or start real MCP/A2A servers — instead, it executes the same data-layer logic and presents the results with animated step-by-step logging.

### How It Works

1. **Query Parsing**: The `run_simulation()` function detects skills and leave-related keywords in the query
2. **Step Generation**: It creates a list of pipeline steps with realistic timing and phase labels
3. **Animated Rendering**: Each step is rendered with a 450ms delay, updating phase indicators and the log panel
4. **Results Display**: After all steps complete, a dataframe of matched employees with vacation data is shown

### Supported Query Patterns

The simulation engine recognizes these skill keywords: `python`, `java`, `react`, `typescript`, `go`, `aws`, `docker`, `kubernetes`, `terraform`, `sql`, `spark`, `tensorflow`, `node.js`, `redis`, `postgresql`.

And these leave-related keywords: `vacation`, `leave`, `holiday`, `days off`, `pto`, `time off`, `remaining`.

### Sample Queries

- "Find a developer with Python skills and check their remaining vacation days"
- "Search for employees who know AWS and show their vacation balance"
- "List all React developers and their remaining leave days"
- "Find Kubernetes experts and check their time off"

---

## Sidebar

The sidebar displays:

- **Tech Stack** cards: Strands SDK, MCP, A2A with their key classes
- **System Status** metrics: agent count, MCP tool count, employee count, model name
- **Install command**: `pip install strands-agents strands-agents[a2a]`

---

## Theming

### Streamlit Config (`.streamlit/config.toml`)

```toml
[theme]
primaryColor="#00b894"              # Strands green
backgroundColor="#0a0b0f"           # Dark background
secondaryBackgroundColor="#12131a"  # Surface color
textColor="#e4e5ed"                 # Light text
font="sans serif"
```

### Custom CSS (`static/styles.css`)

The CSS file applies custom fonts, colors, and component overrides:

- **Fonts**: Outfit (headings), DM Mono (code/badges)
- **Color palette**: strands green (#00b894), MCP gold (#fdcb6e), A2A coral (#e17055)
- **Component overrides**: tabs, buttons, inputs, metrics, dataframes

### Color Constants

All colors are defined in the `C` dictionary at the top of `app.py`:

```python
C = {
    "strands": "#00b894",    # Green  — Strands Agent
    "mcp":     "#fdcb6e",    # Gold   — MCP Protocol
    "a2a":     "#e17055",    # Coral  — A2A Protocol
    "success": "#00cec9",    # Teal   — Success states
    "accent":  "#6c5ce7",    # Purple — General accent
    "surface": "#12131a",    # Dark   — Card backgrounds
    "border":  "#1e2030",    # Darker — Borders
    "text":    "#e4e5ed",    # Light  — Primary text
    "muted":   "#6b6e82",    # Gray   — Secondary text
    "dim":     "#444760",    # Dimmer — Tertiary text
}
```

---

## Customization

### Adding a New Tab

```python
tab_sim, tab_arch, tab_agents, tab_data, tab_code, tab_new = st.tabs([
    "🚀 Live Simulation", "🏗️ Architecture", "🤖 Agent Cards",
    "📊 Employee Data", "💻 Implementation", "🆕 My New Tab",
])

with tab_new:
    st.markdown("### My Custom Tab")
    st.write("Add your content here.")
```

### Adding a New Sidebar Metric

```python
with st.sidebar:
    c5, c6 = st.columns(2)
    c5.metric("A2A Servers", "2")
    c6.metric("Region", "us-east-1")
```

### Connecting to Live Agents

To replace the mock simulation with real Strands agent calls:

```python
# In the simulation tab, replace run_simulation() with:
from agents.hr_orchestrator import create_hr_orchestrator

agent = create_hr_orchestrator()
result = agent(query)
st.write(result.message)
```

This requires AWS credentials and a running A2A server.

---

## Architecture Diagram

The architecture tab renders an SVG diagram directly in Streamlit using `st.markdown()` with `unsafe_allow_html=True`. The SVG shows:

- **User** → **Strands Agent** (with `Agent(model=BedrockModel(...))` labels)
- **Strands Agent** → **FastMCP Server** via MCPClient (stdio)
- **Strands Agent** → **A2A Server** via A2AAgent
- Color-coded connection lines: green (Strands), gold (MCP), coral (A2A)

To modify the diagram, edit the `arch_svg` variable in the Architecture tab section of `app.py`.

---

## Performance Notes

- The Streamlit app reloads on every interaction (stateless by default)
- `st.session_state` is used to preserve pipeline results across reruns
- The simulation uses `time.sleep(0.45)` per step for the animated log — total animation time is roughly 4 seconds
- Custom CSS is loaded once from `static/styles.css` using `st.markdown(<style>...)`
