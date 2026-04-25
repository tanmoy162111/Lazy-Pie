# Research Report: Lazy Pie Dashboard
Date: 2026-04-24
Depth: Standard

## Executive Summary
Building a real-time operations dashboard for Lazy Pie is technically validated across all four architectural choices: FastAPI + SSE is the established pattern for LangGraph streaming (multiple production guides from 2025-26), `react-d3-tree` handles the hierarchical org chart with custom node rendering, LangGraph's native `interrupt()` function is the correct mechanism for the CEO clarification loop, and SQLite polling at 2-3s cadence is standard for agent monitoring dashboards. One upgrade is recommended: replace `MemorySaver` with `AsyncSqliteSaver` so CEO conversation history persists across server restarts.

---

## Key Findings

### Thread 1: FastAPI + SSE + LangGraph Streaming

**Pattern is fully validated and well-documented for 2025-26.**

- FastAPI serves SSE via `StreamingResponse(generator(), media_type="text/event-stream")` — native, no extra packages
- LangGraph's `astream_events(version="v2")` yields a stream of event dicts per node: `on_chat_model_start`, `on_chat_model_stream`, `on_chat_model_end`
- `get_stream_writer()` (2025 API) lets any LangGraph node emit structured progress messages to the stream without manual callbacks — ideal for the agent activity log
- `stream_mode="messages"` enables token-by-token LLM output for the CEO chat interface
- FastAPI auto-sends SSE keep-alive pings every 15s — no manual heartbeat needed
- Multiple production guides and reference implementations exist (see sources)

**Implementation pattern:**
```python
@app.get("/stream/agents")
async def stream_agents():
    async def event_generator():
        while True:
            agents = db.query(Agent).all()
            yield f"data: {json.dumps([a.to_dict() for a in agents])}\n\n"
            await asyncio.sleep(2)
    return StreamingResponse(event_generator(), media_type="text/event-stream")

@app.post("/chat/ceo")
async def chat_ceo(message: str):
    async def token_stream():
        async for event in ceo_graph.astream_events(
            {"message": message}, version="v2"
        ):
            if event["event"] == "on_chat_model_stream":
                yield f"data: {event['data']['chunk'].content}\n\n"
    return StreamingResponse(token_stream(), media_type="text/event-stream")
```

---

### Thread 2: React Org Chart Libraries

**`react-d3-tree` is the best fit for the Lazy Pie hierarchy.**

| Library | Fit | Notes |
|---------|-----|-------|
| `react-d3-tree` | **Best** | React-native, hierarchical tree layout, `renderCustomNodeElement` for status badges |
| `d3-org-chart` | Good | Traditional org chart shape, horizontal layout, not React-specific |
| `react-flow` | Weak | Designed for flowcharts/networks, not tree hierarchies |
| Syncfusion React Diagram | Good | Full-featured but heavy/commercial |

**Key capability:** `renderCustomNodeElement` prop lets each node render arbitrary JSX — status badge, agent name, current task, model preference all in one card.

**Known dynamic update issue:** When updating tree data via React state, the tree may not re-render. Fix: use the `dataKey` prop (added in recent releases) to force re-render when data changes.

```jsx
<Tree
  data={agentTree}
  dataKey={lastUpdated}  // change this value to trigger re-render
  renderCustomNodeElement={({ nodeDatum }) => (
    <AgentNode agent={nodeDatum} status={statusMap[nodeDatum.agent_id]} />
  )}
/>
```

---

### Thread 3: LangGraph CEO Conversational Mode

**LangGraph's `interrupt()` function is the native, recommended mechanism.**

- `interrupt()` pauses graph execution mid-node and returns a value to the caller
- Caller resumes with `graph.invoke(Command(resume="user response"), thread_config)`
- `MemorySaver` checkpointer (already present in `CEOAgent`) stores full conversation history per `thread_id`
- **Upgrade recommended:** Replace `MemorySaver` with `AsyncSqliteSaver` (from `langgraph-checkpoint-sqlite`) — persists CEO conversation history across server restarts, uses the existing SQLite file

**CEO clarification loop pattern:**
```python
def clarification_node(state):
    question = generate_clarifying_question(state["idea"])
    user_response = interrupt(question)  # pauses, returns to dashboard
    return {"clarifications": state["clarifications"] + [user_response]}

def should_continue_clarifying(state):
    if len(state["clarifications"]) < 3 and needs_more_info(state):
        return "clarification_node"
    return "distribute_directive"
```

**Multi-turn support:** Fully native — loop `clarification_node` until the CEO has enough info, then route to `_distribute_directive`. The CEO system prompt already defines this role accurately.

---

### Thread 4: Real-time Dashboard Patterns for Multi-Agent Systems

**Industry standard in 2025: poll + trace, not pure event-streaming.**

The 5 leading agent observability platforms (Maxim AI, LangSmith, Langfuse, ArizeAI Phoenix, AgentOps) all use the same pattern:
1. **Status polling** — agent state queried at 2-3s intervals
2. **Trace logging** — each agent action written as a span/trace to persistent store
3. **Log streaming** — SSE or WebSocket for live log lines
4. **Metrics board** — aggregate counts (tasks completed, pending, errors)

Our architecture (SQLite poll + SSE) matches this pattern exactly. We don't need Redis or a message queue — that's for distributed multi-process deployments. Lazy Pie runs in one process.

**4 dashboard panels used by all major platforms:**
- Status board (agent × status badge)
- Activity timeline (log stream)  
- Task board (assigned task per agent, progress)
- Hierarchy view (org chart with live state overlay)

---

### Thread 5: ChatDev 2.0 Architecture Reference

**ChatDev 2.0 (Jan 2026) is the closest public reference implementation.**

- Frontend: Vue 3 + Vite, node-based canvas (each agent = a node, interactions = edges)
- Real-time logs streamed during agent execution
- Human-in-the-loop feedback integrated into the execution panel
- 3 panels: Tutorial, Workflow Canvas, Launch & Monitoring

**Key difference from Lazy Pie:** ChatDev 2.0 is a generic multi-agent platform (users build agents). Lazy Pie has a fixed company hierarchy — the dashboard is an *operations interface*, not an agent builder.

**What to borrow:** The 3-panel layout (chat | monitoring | task board), real-time log panel UI pattern, and human-in-the-loop feedback mechanism.

**What NOT to borrow:** The node canvas (we don't need drag-and-drop agent building).

---

## Synthesis

### Supporting the Architecture

1. **FastAPI + SSE + LangGraph is production-proven.** Multiple 2025-26 guides with complete code exist. `astream_events(version="v2")` + `get_stream_writer()` gives token streaming and node-level progress events with minimal wiring.

2. **CEO `interrupt()` loop is the right abstraction.** It maps naturally to "CEO asks clarifying question, pauses for user response, resumes." `AsyncSqliteSaver` makes this durable across restarts at zero extra infrastructure cost.

3. **`react-d3-tree` + custom nodes is the correct org chart choice.** The `renderCustomNodeElement` prop gives full control over node appearance (status badge, current task, model indicator). Dynamic updates need the `dataKey` workaround — documented and simple.

### Risks and Unknowns

1. **`react-d3-tree` dynamic update latency.** If the `dataKey` prop re-renders the full tree on every 2s poll, large trees (50 nodes) may flicker. Mitigation: debounce updates; only re-render when status actually changes (diff before triggering `dataKey` change).

2. **Ollama response quality for CEO clarification.** `gemma4:e2b` powers the CEO. If the model produces poor-quality clarifying questions, the CEO chat experience degrades. Mitigation: add Claude API as a fallback in `ModelRouter` (already has `CLOUD_FALLBACK` dict) triggered when `prefer_cloud=True`.

3. **In-process SQLite concurrency.** FastAPI (async) + SQLAlchemy + SQLite can hit lock contention if multiple agents write simultaneously. Mitigation: use `check_same_thread=False` and a connection pool, or upgrade to SQLite WAL mode (`PRAGMA journal_mode=WAL`).

### What Would Change This Conclusion

- If Ollama quality is too poor for CEO chat → switch CEO model to Claude API (already wired in `ModelRouter`)
- If 50-agent tree re-renders cause visible flicker → replace `react-d3-tree` with `d3-org-chart` (manual D3, more control over update granularity)
- If CEO conversation must survive process crashes reliably → `AsyncSqliteSaver` is the minimum; if the DB itself must be durable under concurrent writes, migrate to PostgreSQL

---

## Recommendation

Proceed to PRD. All four architectural choices are validated by 2025-26 production implementations:

| Decision | Choice | Validation |
|----------|--------|-----------|
| Backend transport | FastAPI + SSE | Multiple production guides; native LangGraph integration |
| Frontend framework | React + Vite | `react-d3-tree` custom nodes; best org-chart ecosystem |
| CEO conversational mode | LangGraph `interrupt()` + `AsyncSqliteSaver` | Native LangGraph HITL pattern; upgrade from `MemorySaver` |
| Agent state delivery | SQLite poll every 2s via SSE | Industry standard; no new infra needed |

**One pre-PRD upgrade:** Add `langgraph-checkpoint-sqlite` to `pyproject.toml` and replace `MemorySaver` with `AsyncSqliteSaver` in `CEOAgent`. This is a 3-line change and prevents conversation history loss on server restart.

---

## Data Freshness Notes

- All sources are from 2025-2026. No stale data flags required.
- ChatDev 2.0 released January 7, 2026 — architecture details are current.

---

## Sources

- [Streaming AI Agent with FastAPI & LangGraph (2025-26 Guide)](https://dev.to/kasi_viswanath/streaming-ai-agent-with-fastapi-langgraph-2025-26-guide-1nkn) — 2025-26
- [How to use Server-Sent Events with FastAPI and React](https://www.softgrade.org/sse-with-fastapi-react-langgraph/) — 2025
- [Server-Sent Events (SSE) - FastAPI Official Docs](https://fastapi.tiangolo.com/tutorial/server-sent-events/) — current
- [LangGraph Streaming - LangChain Docs](https://docs.langchain.com/oss/python/langgraph/streaming) — current
- [react-d3-tree - npm](https://www.npmjs.com/package/react-d3-tree) — current
- [react-d3-tree GitHub](https://github.com/bkrem/react-d3-tree) — current
- [LangGraph Interrupts - LangChain Docs](https://docs.langchain.com/oss/python/langgraph/interrupts) — current
- [Making it easier to build human-in-the-loop agents with interrupt](https://blog.langchain.com/making-it-easier-to-build-human-in-the-loop-agents-with-interrupt/) — 2025
- [Mastering LangGraph Checkpointing: Best Practices for 2025](https://sparkco.ai/blog/mastering-langgraph-checkpointing-best-practices-for-2025) — 2025
- [The Complete Guide to AI Agent Monitoring (2025)](https://www.getmaxim.ai/articles/the-complete-guide-to-ai-agent-monitoring-2025/) — 2025
- [AI Agent Dashboard & Platforms: 2026 Comparison Guide](https://thecrunch.io/ai-agent-dashboard/) — 2026
- [ChatDev 2.0 GitHub](https://github.com/OpenBMB/ChatDev) — Jan 2026
- [LangGraph interrupt-workflow-template (FastAPI + Next.js)](https://github.com/KirtiJha/langgraph-interrupt-workflow-template) — 2025
