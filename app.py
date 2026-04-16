"""
app.py — Enterprise HR & Employee Operations System
====================================================
Streamlit frontend showcasing a multi-agent HR system built with:
  • Strands Agents SDK (Agent, @tool, BedrockModel)
  • MCP (MCPClient + FastMCP server)
  • A2A (A2AAgent + A2AServer)

Run:
    streamlit run app.py
"""

import sys, os, time, json
import streamlit as st
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from data.employees import EMPLOYEES, LEAVE_RECORDS

# ── Page Config ──────────────────────────────────────────────────────
st.set_page_config(page_title="Enterprise HR Agent System", page_icon="🤖", layout="wide", initial_sidebar_state="expanded")

css_path = os.path.join(os.path.dirname(__file__), "static", "styles.css")
if os.path.exists(css_path):
    with open(css_path) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── Color constants ──────────────────────────────────────────────────
C = {"strands": "#00b894", "mcp": "#fdcb6e", "a2a": "#e17055", "success": "#00cec9", "accent": "#6c5ce7",
     "surface": "#12131a", "border": "#1e2030", "text": "#e4e5ed", "muted": "#6b6e82", "dim": "#444760"}

def badge(label, color):
    return (f'<span style="display:inline-block;padding:2px 10px;border-radius:4px;'
            f'background:{color}18;color:{color};font-family:monospace;font-size:12px;'
            f'font-weight:500;border:1px solid {color}33;">{label}</span>')

def card_html(title, subtitle, items, color, icon):
    caps = "".join(f'<span style="padding:2px 8px;border-radius:4px;background:{color}15;color:{color};'
                   f'font-family:monospace;font-size:11px;border:1px solid {color}22;">{c}</span>' for c in items)
    return (f'<div style="background:{C["surface"]};border:1px solid {C["border"]};border-radius:8px;padding:20px;'
            f'position:relative;overflow:hidden;">'
            f'<div style="position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(90deg,{color},transparent);"></div>'
            f'<div style="display:flex;align-items:center;gap:10px;margin-bottom:14px;">'
            f'<span style="font-size:24px;">{icon}</span><div>'
            f'<div style="font-weight:600;font-size:15px;color:{C["text"]};">{title}</div>'
            f'<div style="font-family:monospace;font-size:11px;color:{C["muted"]};">{subtitle}</div></div></div>'
            f'<div style="display:flex;flex-wrap:wrap;gap:4px;">{caps}</div></div>')


# ── Simulation engine (runs locally with mock data) ──────────────────
def run_simulation(query: str):
    """Simulates the Strands → MCP → A2A pipeline with mock timing."""
    steps = []
    query_lower = query.lower()

    # Detect skill
    detected_skill = None
    for sk in ["python","java","react","typescript","go","aws","docker","kubernetes","terraform","sql","spark","tensorflow","node.js","redis","postgresql"]:
        if sk in query_lower:
            detected_skill = sk.capitalize()
            if sk == "node.js": detected_skill = "Node.js"
            elif sk == "aws": detected_skill = "AWS"
            elif sk == "postgresql": detected_skill = "PostgreSQL"
            break

    needs_vacation = any(w in query_lower for w in ["vacation","leave","holiday","days off","pto","time off","remaining"])

    # Step 1: Strands Agent parses intent
    steps.append({"phase": "strands", "action": "BedrockModel → Parsing user intent",
                  "detail": f"Model: amazon.nova-pro-v1:0 | Detected: skill={detected_skill}, vacation={needs_vacation}",
                  "ms": 120})

    # Step 2-3: MCP tool calls
    matched = []
    if detected_skill:
        steps.append({"phase": "mcp", "action": f"MCPClient → stdio_client → get_skills(skill=\"{detected_skill}\")",
                      "detail": "Transport: stdio | Server: hr-employee-tools (FastMCP)", "ms": 185})
        matched = [e for e in EMPLOYEES if any(s.lower() == detected_skill.lower() for s in e["skills"])]
        steps.append({"phase": "mcp", "action": f"MCP tool result: {len(matched)} employees matched",
                      "detail": f"IDs: {[e['id'] for e in matched]}", "ms": 45})

        ids = [e["id"] for e in matched]
        steps.append({"phase": "mcp", "action": f"MCPClient → get_employee_records(ids={ids})",
                      "detail": f"Retrieved {len(matched)} full records", "ms": 92})

    # Step 4-5: A2A delegation
    vacation_data = {}
    if needs_vacation and matched:
        steps.append({"phase": "a2a", "action": "A2AAgent → Discovering Payroll Agent Card",
                      "detail": "GET http://127.0.0.1:9001/.well-known/agent-card.json", "ms": 68})
        steps.append({"phase": "a2a", "action": "A2AAgent → Sending check_vacation_balance task via A2A JSON-RPC",
                      "detail": f"Payload: employee_ids={[e['id'] for e in matched]}", "ms": 210})
        for e in matched:
            rec = LEAVE_RECORDS.get(e["id"], {})
            vacation_data[e["id"]] = {"total_days": rec.get("total_days",0), "used_days": rec.get("used_days",0),
                                      "remaining_days": rec.get("total_days",0) - rec.get("used_days",0),
                                      "sick_days_used": rec.get("sick_days_used",0), "pending_requests": rec.get("pending_requests",0)}
        steps.append({"phase": "a2a", "action": f"A2A result: Vacation data received for {len(vacation_data)} employees",
                      "detail": "Status: completed", "ms": 35})

    # Step 6: Synthesis
    steps.append({"phase": "strands", "action": "Strands Agent → Synthesizing final response",
                  "detail": "Combining MCP results + A2A vacation data into structured answer", "ms": 65})

    return {"steps": steps, "matched": matched, "vacation": vacation_data, "skill": detected_skill}


# ══════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🤖 HR Agent System")
    st.markdown(f'<p style="font-size:13px;color:{C["muted"]};margin-top:-10px;">Strands Agents SDK Demo</p>', unsafe_allow_html=True)
    st.divider()
    st.markdown("#### Tech Stack")
    for icon, name, color, desc in [
        ("🧠", "Strands Agents SDK", C["strands"], "Agent, @tool, BedrockModel"),
        ("🔌", "MCP (MCPClient + FastMCP)", C["mcp"], "stdio_client, get_skills(), get_employee_records()"),
        ("🌐", "A2A (A2AAgent + A2AServer)", C["a2a"], "Agent Card, JSON-RPC, cross-agent tasks"),
    ]:
        st.markdown(f'<div style="background:{C["surface"]};border:1px solid {C["border"]};border-radius:8px;padding:14px;margin-bottom:10px;">'
                    f'<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;">'
                    f'<span style="font-size:16px;">{icon}</span>'
                    f'<span style="color:{color};font-family:monospace;font-size:12px;font-weight:500;">{name}</span></div>'
                    f'<p style="font-size:11px;color:{C["muted"]};margin:0;font-family:monospace;">{desc}</p></div>', unsafe_allow_html=True)
    st.divider()
    st.markdown("#### System Status")
    c1, c2 = st.columns(2)
    c1.metric("Agents", "2")
    c2.metric("MCP Tools", "4")
    c3, c4 = st.columns(2)
    c3.metric("Employees", str(len(EMPLOYEES)))
    c4.metric("Model", "Claude Sonnet")
    st.divider()
    st.markdown(f'<p style="font-size:11px;color:{C["dim"]};font-family:monospace;text-align:center;">'
                f'pip install strands-agents strands-agents[a2a]</p>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════
st.markdown(f'<div style="margin-bottom:8px;"><span style="font-family:monospace;font-size:11px;color:{C["strands"]};'
            f'text-transform:uppercase;letter-spacing:0.15em;">● Strands Agents SDK + MCP + A2A</span></div>', unsafe_allow_html=True)
st.title("Enterprise HR & Employee Operations")
st.markdown(f'<p style="font-size:15px;color:{C["muted"]};max-width:700px;line-height:1.6;margin-top:-10px;">'
            f'A distributed agent system built with <strong style="color:{C["strands"]};">Strands Agents SDK</strong> '
            f'(<code>Agent</code>, <code>@tool</code>, <code>BedrockModel</code>), '
            f'<strong style="color:{C["mcp"]};">MCPClient</strong> + <strong style="color:{C["mcp"]};">FastMCP</strong>, and '
            f'<strong style="color:{C["a2a"]};">A2AAgent</strong> + <strong style="color:{C["a2a"]};">A2AServer</strong>.</p>', unsafe_allow_html=True)
st.markdown("---")

tab_sim, tab_arch, tab_agents, tab_data, tab_code = st.tabs([
    "🚀 Live Simulation", "🏗️ Architecture", "🤖 Agent Cards", "📊 Employee Data", "💻 Implementation"])


# ══════════════════════════════════════════════════════════════════════
# TAB 1: LIVE SIMULATION
# ══════════════════════════════════════════════════════════════════════
with tab_sim:
    st.markdown("### Run the Strands Agent Pipeline")
    st.markdown(f'<p style="font-size:13px;color:{C["muted"]};">Enter a query and watch the Strands Agent orchestrate MCP tool calls and A2A delegation.</p>', unsafe_allow_html=True)

    samples = ["Find a developer with Python skills and check their remaining vacation days",
               "Search for employees who know AWS and show their vacation balance",
               "List all React developers and their remaining leave days",
               "Find Kubernetes experts and check their time off"]

    ci, cb = st.columns([5, 1])
    with ci: query = st.text_input("Query", value=samples[0], label_visibility="collapsed", placeholder="Enter an HR query...")
    with cb: run = st.button("▶ Execute", type="primary", use_container_width=True)

    st.markdown(f'<p style="font-size:11px;color:{C["dim"]};font-family:monospace;margin-top:-5px;">SAMPLE QUERIES</p>', unsafe_allow_html=True)
    scols = st.columns(len(samples))
    for i, sq in enumerate(samples):
        with scols[i]:
            if st.button(sq[:38]+"..." if len(sq)>38 else sq, key=f"s_{i}", use_container_width=True):
                st.session_state["_sq"] = sq; st.rerun()
    if "_sq" in st.session_state:
        query = st.session_state.pop("_sq"); run = True

    st.markdown("---")

    if run and query.strip():
        st.markdown("#### ⚡ Strands Agent Pipeline Execution")
        result = run_simulation(query)
        # Phase indicators
        pcols = st.columns(4)
        phases = [("strands","Strands Agent",C["strands"]), ("mcp","MCPClient",C["mcp"]), ("a2a","A2AAgent",C["a2a"]), ("done","Complete",C["success"])]
        ph_placeholders = {}
        for idx, (k,l,c) in enumerate(phases):
            with pcols[idx]:
                ph_placeholders[k] = st.empty()
                ph_placeholders[k].markdown(f'<div style="background:{C["surface"]};border:1px solid {C["border"]};border-radius:6px;padding:8px 12px;text-align:center;">'
                                            f'<span style="font-family:monospace;font-size:12px;color:{C["dim"]};">{l}</span></div>', unsafe_allow_html=True)

        log_container = st.container()
        log_ph = log_container.empty()
        log_lines = []
        phase_colors = {"strands": C["strands"], "mcp": C["mcp"], "a2a": C["a2a"]}
        phase_labels = {"strands": "STRANDS", "mcp": "MCP", "a2a": "A2A"}
        current_phase = None

        for step in result["steps"]:
            p = step["phase"]
            if p != current_phase:
                current_phase = p
                col = phase_colors[p]
                lbl = phase_labels[p]
                ph_placeholders[p].markdown(f'<div style="background:{col}12;border:1px solid {col}44;border-radius:6px;padding:8px 12px;text-align:center;">'
                                            f'<span style="font-family:monospace;font-size:12px;color:{col};font-weight:600;">● {lbl}</span></div>', unsafe_allow_html=True)

            col = phase_colors[p]
            sc = C["success"] if "result" in step["action"].lower() or "synth" in step["action"].lower() else C["muted"]
            log_lines.append(f'<div style="display:flex;gap:10px;padding:4px 0;font-family:monospace;font-size:12px;">'
                             f'<span style="color:{col};min-width:70px;font-weight:500;">[{phase_labels[p]}]</span>'
                             f'<span style="color:{sc};flex:1;">{step["action"]}</span>'
                             f'<span style="color:{C["dim"]};min-width:45px;text-align:right;">{step["ms"]}ms</span></div>')
            if step["detail"]:
                log_lines.append(f'<div style="padding:1px 0 4px 80px;font-family:monospace;font-size:11px;color:{C["dim"]};">↳ {step["detail"]}</div>')

            log_ph.markdown(f'<div style="background:rgba(0,0,0,0.4);border:1px solid {C["border"]};border-radius:8px;padding:16px;max-height:350px;overflow-y:auto;">{"".join(log_lines)}</div>', unsafe_allow_html=True)
            time.sleep(0.45)

        ph_placeholders["done"].markdown(f'<div style="background:rgba(0,206,201,0.08);border:1px solid rgba(0,206,201,0.3);border-radius:6px;padding:8px 12px;text-align:center;">'
                                         f'<span style="font-family:monospace;font-size:12px;color:{C["success"]};font-weight:600;">✓ Complete</span></div>', unsafe_allow_html=True)
        time.sleep(0.3)

        st.markdown("---")
        st.markdown("#### ✅ Pipeline Results")
        m1,m2,m3,m4 = st.columns(4)
        total_ms = sum(s["ms"] for s in result["steps"])
        m1.metric("Employees Found", len(result["matched"]))
        m2.metric("Pipeline Steps", len(result["steps"]))
        m3.metric("Total Duration", f"{total_ms} ms")
        m4.metric("Status", "COMPLETED")

        if result["matched"]:
            st.markdown("##### Matched Employees & Vacation Data")
            rows = []
            for emp in result["matched"]:
                vac = result["vacation"].get(emp["id"], {})
                rows.append({"ID": emp["id"], "Name": emp["name"], "Role": emp["role"], "Department": emp["department"],
                             "Skills": ", ".join(emp["skills"]), "Location": emp["location"],
                             "Total Days": vac.get("total_days","—"), "Used": vac.get("used_days","—"),
                             "Remaining": vac.get("remaining_days","—"), "Pending": vac.get("pending_requests","—")})
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# ══════════════════════════════════════════════════════════════════════
# TAB 2: ARCHITECTURE
# ══════════════════════════════════════════════════════════════════════
with tab_arch:
    st.markdown("### System Architecture")
    st.markdown(f'<p style="font-size:13px;color:{C["muted"]};">How Strands Agent, MCPClient, and A2AAgent interact.</p>', unsafe_allow_html=True)

    arch_svg = f"""<div style="background:{C["surface"]};border:1px solid {C["border"]};border-radius:10px;padding:30px 20px;overflow-x:auto;">
    <svg viewBox="0 0 840 440" xmlns="http://www.w3.org/2000/svg" style="width:100%;max-width:840px;margin:0 auto;display:block;">
        <defs>
            <marker id="as" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="{C['strands']}" opacity="0.6"/></marker>
            <marker id="am" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="{C['mcp']}" opacity="0.6"/></marker>
            <marker id="aa" markerWidth="8" markerHeight="6" refX="8" refY="3" orient="auto"><path d="M0,0 L8,3 L0,6" fill="{C['a2a']}" opacity="0.6"/></marker>
        </defs>
        <rect x="15" y="170" width="140" height="90" rx="8" fill="{C['surface']}" stroke="{C['border']}"/>
        <text x="85" y="198" text-anchor="middle" fill="{C['dim']}" font-size="10" font-family="monospace">USER</text>
        <text x="85" y="218" text-anchor="middle" fill="{C['text']}" font-size="12" font-family="sans-serif" font-weight="500">HR Manager</text>
        <text x="85" y="248" text-anchor="middle" fill="{C['dim']}" font-size="9" font-family="monospace">"Find Python dev..."</text>
        <line x1="155" y1="215" x2="235" y2="215" stroke="{C['strands']}" stroke-width="1.5" stroke-dasharray="6 3" marker-end="url(#as)" opacity="0.5"/>
        <rect x="240" y="135" width="185" height="160" rx="10" fill="{C['surface']}" stroke="{C['strands']}" stroke-width="1.5"/>
        <rect x="240" y="135" width="185" height="3" rx="2" fill="{C['strands']}"/>
        <text x="332" y="162" text-anchor="middle" fill="{C['strands']}" font-size="9" font-family="monospace" font-weight="600">STRANDS AGENT</text>
        <text x="332" y="185" text-anchor="middle" fill="{C['text']}" font-size="13" font-family="sans-serif" font-weight="600">HR Orchestrator</text>
        <text x="332" y="205" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">Agent(model=BedrockModel(...))</text>
        <text x="332" y="222" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">tools=[mcp_client,</text>
        <text x="332" y="237" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">  delegate_to_payroll]</text>
        <text x="332" y="257" text-anchor="middle" fill="{C['dim']}" font-size="9" font-family="monospace">system_prompt=&quot;...&quot;</text>
        <text x="332" y="275" text-anchor="middle" fill="{C['dim']}" font-size="8" font-family="monospace">Claude Sonnet via Bedrock</text>
        <line x1="332" y1="295" x2="332" y2="340" stroke="{C['mcp']}" stroke-width="1.5" stroke-dasharray="6 3" marker-end="url(#am)" opacity="0.5"/>
        <text x="348" y="320" fill="{C['mcp']}" font-size="8" font-family="monospace" opacity="0.7">MCPClient</text>
        <rect x="245" y="345" width="175" height="80" rx="8" fill="{C['surface']}" stroke="{C['mcp']}" stroke-width="1.5"/>
        <rect x="245" y="345" width="175" height="3" rx="2" fill="{C['mcp']}"/>
        <text x="332" y="370" text-anchor="middle" fill="{C['mcp']}" font-size="9" font-family="monospace" font-weight="600">FastMCP SERVER</text>
        <text x="332" y="387" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">@mcp.tool get_skills()</text>
        <text x="332" y="400" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">@mcp.tool get_employee_records()</text>
        <text x="332" y="413" text-anchor="middle" fill="{C['dim']}" font-size="8" font-family="monospace">transport: stdio</text>
        <line x1="425" y1="215" x2="545" y2="215" stroke="{C['a2a']}" stroke-width="1.5" stroke-dasharray="6 3" marker-end="url(#aa)" opacity="0.5"/>
        <text x="485" y="205" text-anchor="middle" fill="{C['a2a']}" font-size="8" font-family="monospace" opacity="0.7">A2AAgent</text>
        <rect x="550" y="145" width="185" height="140" rx="10" fill="{C['surface']}" stroke="{C['a2a']}" stroke-width="1.5"/>
        <rect x="550" y="145" width="185" height="3" rx="2" fill="{C['a2a']}"/>
        <text x="642" y="170" text-anchor="middle" fill="{C['a2a']}" font-size="9" font-family="monospace" font-weight="600">A2A SERVER</text>
        <text x="642" y="193" text-anchor="middle" fill="{C['text']}" font-size="13" font-family="sans-serif" font-weight="600">Payroll &amp; Leave</text>
        <text x="642" y="213" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">Agent(model=BedrockModel(...))</text>
        <text x="642" y="230" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">@tool check_vacation_balance</text>
        <text x="642" y="247" text-anchor="middle" fill="{C['muted']}" font-size="9" font-family="monospace">@tool submit_leave_request</text>
        <text x="642" y="264" text-anchor="middle" fill="{C['dim']}" font-size="8" font-family="monospace">A2AServer(agent, port=9001)</text>
        <rect x="250" y="25" width="160" height="55" rx="8" fill="{C['surface']}" stroke="{C['border']}"/>
        <text x="330" y="48" text-anchor="middle" fill="{C['dim']}" font-size="10" font-family="monospace">EMPLOYEE DB</text>
        <text x="330" y="65" text-anchor="middle" fill="{C['muted']}" font-size="10" font-family="monospace">PostgreSQL</text>
        <line x1="330" y1="80" x2="330" y2="135" stroke="{C['mcp']}" stroke-width="1" stroke-dasharray="4 4" opacity="0.3"/>
        <rect x="555" y="330" width="175" height="50" rx="8" fill="{C['surface']}" stroke="{C['border']}"/>
        <text x="642" y="352" text-anchor="middle" fill="{C['dim']}" font-size="10" font-family="monospace">LEAVE MANAGEMENT</text>
        <text x="642" y="368" text-anchor="middle" fill="{C['muted']}" font-size="10" font-family="monospace">AWS Lambda</text>
        <line x1="642" y1="285" x2="642" y2="330" stroke="{C['a2a']}" stroke-width="1" stroke-dasharray="4 4" opacity="0.3"/>
        <g transform="translate(660,30)">
            <line x1="0" y1="0" x2="20" y2="0" stroke="{C['strands']}" stroke-width="1.5"/><text x="26" y="4" fill="{C['dim']}" font-size="9" font-family="monospace">Strands</text>
            <line x1="0" y1="16" x2="20" y2="16" stroke="{C['mcp']}" stroke-width="1.5"/><text x="26" y="20" fill="{C['dim']}" font-size="9" font-family="monospace">MCP</text>
            <line x1="0" y1="32" x2="20" y2="32" stroke="{C['a2a']}" stroke-width="1.5"/><text x="26" y="36" fill="{C['dim']}" font-size="9" font-family="monospace">A2A</text>
        </g>
    </svg></div>"""
    st.markdown(arch_svg, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Execution Flow")
    flow = [
        ("01","User Query → Strands Agent","strands","The `Agent(model=BedrockModel(...), tools=[...])` receives the query. The BedrockModel sends it to Claude Sonnet on Amazon Bedrock. The agent loop parses intent and decides which tools to call.",
         "The model handles orchestration — no step definitions or workflow graphs needed. Just `@tool` functions and a system prompt."),
        ("02","MCPClient → FastMCP Server","mcp","The Strands agent calls `get_skills()` and `get_employee_records()` via `MCPClient(lambda: stdio_client(...))`. The MCPClient manages the MCP protocol over stdio transport.",
         "The FastMCP server (`@mcp.tool`) exposes these as standardized tools. Any MCP-compatible client can consume them."),
        ("03","A2AAgent → Payroll A2AServer","a2a","For vacation data, the agent calls `delegate_to_payroll()` which uses `A2AAgent(endpoint=...)` to send a task via A2A JSON-RPC. The Payroll Agent discovers capabilities from the Agent Card.",
         "The `A2AServer(agent=strands_agent)` wraps the Payroll Strands Agent and exposes it over the A2A protocol. Both agents use BedrockModel independently."),
        ("04","Response Synthesis","strands","The Strands agent loop collects all tool results — MCP employee data + A2A vacation balances — and synthesizes a structured answer via BedrockModel.",
         "The agent returns an `AgentResult` with the final response. The entire flow is powered by the Strands agent loop — no manual orchestration code."),
    ]
    for num, title, phase, desc, detail in flow:
        color = {"strands":C["strands"],"mcp":C["mcp"],"a2a":C["a2a"]}[phase]
        with st.expander(f"Step {num} — {title}"):
            st.markdown(badge({"strands":"Strands SDK","mcp":"MCP","a2a":"A2A"}[phase], color), unsafe_allow_html=True)
            st.markdown(f"**{desc}**")
            st.caption(detail)


# ══════════════════════════════════════════════════════════════════════
# TAB 3: AGENT CARDS
# ══════════════════════════════════════════════════════════════════════
with tab_agents:
    st.markdown("### Strands Agent Cards")
    st.markdown(f'<p style="font-size:13px;color:{C["muted"]};">Agent Cards enable A2A discovery. The A2AServer publishes them at <code>/.well-known/agent-card.json</code>.</p>', unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(card_html("HR Orchestrator Agent", "Strands Agent + BedrockModel",
                              ["get_skills (MCP)", "get_employee_records (MCP)", "delegate_to_payroll (A2A)", "list_all_skills (MCP)"],
                              C["strands"], "🧠"), unsafe_allow_html=True)
    with c2:
        st.markdown(card_html("Payroll & Leave Agent", "Strands A2AServer + BedrockModel",
                              ["check_vacation_balance", "submit_leave_request", "get_leave_summary"],
                              C["a2a"], "💰"), unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### Raw Agent Card JSON (A2A)")
    t1, t2 = st.tabs(["HR Agent", "Payroll Agent"])
    with t1:
        st.json({"name": "HR Orchestrator Agent", "description": "Central HR agent built with Strands SDK. Uses MCP for employee data and A2A for leave management.",
                 "url": "http://127.0.0.1:9000", "version": "1.0.0",
                 "capabilities": {"streaming": True, "pushNotifications": False},
                 "skills": [{"id": "employee_search", "name": "Employee Search", "description": "Search employees by skill via MCP", "tags": ["mcp","hr"]},
                            {"id": "vacation_check", "name": "Vacation Check", "description": "Check vacation via A2A delegation", "tags": ["a2a","leave"]}],
                 "defaultInputModes": ["text"], "defaultOutputModes": ["text"]})
    with t2:
        st.json({"name": "Payroll & Leave Agent", "description": "Specialized leave management agent. Exposed via Strands A2AServer.",
                 "url": "http://127.0.0.1:9001", "version": "1.0.0",
                 "capabilities": {"streaming": True, "pushNotifications": False},
                 "skills": [{"id": "vacation_balance", "name": "Vacation Balance", "description": "Check remaining vacation days", "tags": ["leave","payroll"]},
                            {"id": "leave_request", "name": "Leave Request", "description": "Submit a new leave request", "tags": ["leave"]},
                            {"id": "leave_summary", "name": "Leave Summary", "description": "Org-wide leave statistics", "tags": ["analytics"]}],
                 "defaultInputModes": ["text"], "defaultOutputModes": ["text"]})


# ══════════════════════════════════════════════════════════════════════
# TAB 4: EMPLOYEE DATA
# ══════════════════════════════════════════════════════════════════════
with tab_data:
    st.markdown("### Employee Database")
    st.markdown(f'<p style="font-size:13px;color:{C["muted"]};">Data served by the FastMCP Server via <code>@mcp.tool</code> functions.</p>', unsafe_allow_html=True)

    all_skills = sorted(set(s for e in EMPLOYEES for s in e["skills"]))
    all_depts = sorted(set(e["department"] for e in EMPLOYEES))
    fc1, fc2 = st.columns(2)
    with fc1: sf = st.multiselect("Filter by Skill", all_skills)
    with fc2: df_filter = st.multiselect("Filter by Department", all_depts)

    filtered = EMPLOYEES
    if sf: filtered = [e for e in filtered if any(s in e["skills"] for s in sf)]
    if df_filter: filtered = [e for e in filtered if e["department"] in df_filter]

    rows = []
    for emp in filtered:
        lr = LEAVE_RECORDS.get(emp["id"], {})
        rows.append({"ID": emp["id"], "Name": emp["name"], "Role": emp["role"], "Department": emp["department"],
                     "Skills": ", ".join(emp["skills"]), "Location": emp["location"], "Hire Date": emp["hire_date"],
                     "Vacation Total": lr.get("total_days","—"), "Used": lr.get("used_days","—"),
                     "Remaining": lr.get("total_days",0) - lr.get("used_days",0),
                     "Sick Days": lr.get("sick_days_used","—"), "Pending": lr.get("pending_requests","—")})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.caption(f"Showing {len(filtered)} of {len(EMPLOYEES)} employees")


# ══════════════════════════════════════════════════════════════════════
# TAB 5: IMPLEMENTATION CODE
# ══════════════════════════════════════════════════════════════════════
with tab_code:
    st.markdown("### Implementation Code")
    st.markdown(f'<p style="font-size:13px;color:{C["muted"]};">Real Strands Agents SDK code — <code>from strands import Agent, tool</code></p>', unsafe_allow_html=True)

    ct1, ct2, ct3 = st.tabs(["🧠 HR Orchestrator (Strands)", "🔌 MCP Server (FastMCP)", "🌐 Payroll Agent (A2A)"])

    with ct1:
        st.code('''"""HR Orchestrator Agent — Strands Agents SDK"""
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands.tools.mcp import MCPClient
from strands.agent.a2a_agent import A2AAgent
from mcp import stdio_client, StdioServerParameters

# ── 1. Bedrock Model (Claude Sonnet via Amazon Bedrock) ──
bedrock_model = BedrockModel(
    model_id="amazon.nova-pro-v1:0",
    region_name="us-east-1",
    temperature=0.2,
    max_tokens=4096,
)

# ── 2. MCP Client (connects to HR FastMCP server via stdio) ──
mcp_client = MCPClient(
    lambda: stdio_client(
        StdioServerParameters(
            command="python",
            args=["mcp_server/server.py"],
        )
    )
)

# ── 3. A2A Agent (connects to Payroll A2AServer) ──
payroll_a2a_agent = A2AAgent(
    endpoint="http://127.0.0.1:9001",
    name="payroll_leave_agent",
)

# ── 4. Local tool for A2A delegation ──
@tool
def delegate_to_payroll(request: str) -> str:
    """Delegate leave/vacation request to Payroll Agent via A2A."""
    result = payroll_a2a_agent(request)
    return str(result.message["content"][0]["text"])

# ── 5. Create the Orchestrator Agent ──
hr_agent = Agent(
    model=bedrock_model,
    tools=[
        mcp_client,            # MCP tools loaded automatically
        delegate_to_payroll,   # A2A delegation via @tool
    ],
    system_prompt="""You are an HR Operations Agent.
    Use MCP tools to search employees and retrieve records.
    Use delegate_to_payroll for vacation/leave queries.""",
)

# ── 6. Run ──
response = hr_agent(
    "Find Python developers and check their remaining vacation days"
)
print(response)''', language="python")

    with ct2:
        st.code('''"""MCP Server for HR Tools — built with FastMCP"""
from mcp.server import FastMCP
from data.employees import EMPLOYEES

# Create FastMCP server
mcp = FastMCP("hr-employee-tools")

@mcp.tool(description="Search employees by a specific skill.")
def get_skills(skill: str) -> list[dict]:
    """Search employees who possess a given skill."""
    skill_lower = skill.lower()
    return [
        {
            "id": emp["id"],
            "name": emp["name"],
            "role": emp["role"],
            "department": emp["department"],
            "skills": emp["skills"],
        }
        for emp in EMPLOYEES
        if any(s.lower() == skill_lower for s in emp["skills"])
    ]

@mcp.tool(description="Retrieve full employee records by IDs.")
def get_employee_records(employee_ids: list[str]) -> dict:
    """Return complete employee records for a list of IDs."""
    records = [e for e in EMPLOYEES if e["id"] in employee_ids]
    return {"employees": records, "count": len(records)}

@mcp.tool(description="Get all available skills in the org.")
def list_all_skills() -> list[str]:
    """Return all unique skills across employees."""
    return sorted(set(s for e in EMPLOYEES for s in e["skills"]))

@mcp.tool(description="Get headcount by department.")
def get_department_stats() -> dict:
    """Return employee count per department."""
    stats = {}
    for emp in EMPLOYEES:
        stats[emp["department"]] = stats.get(emp["department"], 0) + 1
    return stats

# Run with stdio transport (consumed by MCPClient)
if __name__ == "__main__":
    mcp.run(transport="stdio")''', language="python")

    with ct3:
        st.code('''"""Payroll & Leave Agent — Strands A2AServer"""
from strands import Agent, tool
from strands.models.bedrock import BedrockModel
from strands.multiagent.a2a import A2AServer
from data.employees import LEAVE_RECORDS

# ── Payroll tools (Strands @tool decorator) ──
@tool
def check_vacation_balance(employee_ids: list[str]) -> dict:
    """Check remaining vacation days for employees."""
    balances = {}
    for emp_id in employee_ids:
        rec = LEAVE_RECORDS.get(emp_id, {})
        balances[emp_id] = {
            "total_days": rec.get("total_days", 0),
            "used_days": rec.get("used_days", 0),
            "remaining_days": rec["total_days"] - rec["used_days"],
        }
    return {"vacation_balances": balances}

@tool
def submit_leave_request(employee_id: str, days: int, reason: str) -> dict:
    """Submit a new leave request for an employee."""
    return {
        "request_id": "LR-A1B2C3",
        "employee_id": employee_id,
        "days_requested": days,
        "status": "submitted",
    }

# ── Strands Agent with BedrockModel ──
bedrock_model = BedrockModel(
    model_id="amazon.nova-pro-v1:0",
    region_name="us-east-1",
    temperature=0.1,
)

payroll_agent = Agent(
    model=bedrock_model,
    name="Payroll & Leave Agent",
    description="Handles vacation balances and leave requests.",
    tools=[check_vacation_balance, submit_leave_request],
    system_prompt="You are a Payroll & Leave Agent. Use tools to look up data.",
    callback_handler=None,
)

# ── Wrap in A2AServer ──
a2a_server = A2AServer(
    agent=payroll_agent,
    host="127.0.0.1",
    port=9001,
    version="1.0.0",
)

# Agent Card published at /.well-known/agent-card.json
a2a_server.serve()''', language="python")

    st.markdown("---")
    st.markdown("### Key Strands SDK Patterns Used")
    b1,b2,b3,b4 = st.columns(4)
    for col, icon, title, desc, color in [
        (b1, "🧠", "Agent + BedrockModel", "from strands import Agent; from strands.models.bedrock import BedrockModel", C["strands"]),
        (b2, "🔧", "@tool Decorator", "Turn any Python function into an agent tool with @tool — docstring becomes the LLM description", C["mcp"]),
        (b3, "🔌", "MCPClient + FastMCP", "MCPClient(lambda: stdio_client(...)) connects to FastMCP server — tools loaded automatically", C["mcp"]),
        (b4, "🌐", "A2AAgent + A2AServer", "A2AAgent(endpoint=...) consumes; A2AServer(agent=...) publishes — Agent Card discovery built-in", C["a2a"]),
    ]:
        with col:
            st.markdown(f'<div style="background:{C["surface"]};border:1px solid {C["border"]};border-radius:8px;padding:18px;position:relative;overflow:hidden;min-height:140px;">'
                        f'<div style="position:absolute;top:0;left:0;right:0;height:2px;background:{color};opacity:0.5;"></div>'
                        f'<div style="font-size:24px;margin-bottom:10px;">{icon}</div>'
                        f'<div style="font-weight:600;font-size:13px;color:{C["text"]};margin-bottom:6px;">{title}</div>'
                        f'<div style="color:{C["muted"]};font-size:11px;line-height:1.5;font-family:monospace;">{desc}</div></div>', unsafe_allow_html=True)
