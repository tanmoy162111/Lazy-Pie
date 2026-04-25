# PRD: Lazy Pie Dashboard
**Status:** Approved
**Author:** Tanmoy Kumar Saha
**Date:** 2026-04-24
**Version:** 1.0

---

## 1. Problem Statement

The sole operator of Lazy Pie — an AI-powered software company run by 50 LangGraph agents — has no interface to direct, observe, or control the agent hierarchy. Today, every interaction requires terminal access: issuing directives means writing Python, agent status is invisible unless you read log files, and there is no way to monitor which of the 50 agents is working, idle, or errored at any point in time. This makes the system impossible to use for its stated purpose: running an AI company from a single operations interface.

---

## 2. Goals

- G1: Operator can submit a natural-language project idea to the CEO and receive the first clarifying question within 3 seconds, without writing code.
- G2: All 50 agent statuses are visible on a single org chart screen, refreshing within 3 seconds of any state change.
- G3: A live activity log shows agent actions in real-time, eliminating the need to monitor terminal output.

---

## 3. Non-Goals (Out of Scope)

- No agent configuration editing (system prompts, model assignments, org structure changes)
- No multi-user access or authentication (single local operator only)
- No mobile-responsive design
- No billing or cost-per-token tracking per agent (Paperclip-style financial governance)
- No drag-and-drop agent topology builder (ChatDev-style canvas)
- No external deployment or cloud hosting — local-only tool
- No email or Slack notifications

---

## 4. User Stories

**Must Have (P0)**

- As the Board (operator), I want to type a project idea in plain English and have the CEO ask me clarifying questions so that I can refine the scope before work is distributed to agents.
- As the Board, I want to see all 50 agents displayed in an interactive org chart with live status badges (active/idle/busy/error) so that I know the current operational state of the company at a glance.
- As the Board, I want a live activity log that streams agent actions and LLM output in real-time so that I can see what agents are doing without opening a terminal.

**Should Have (P1)**

- As the Board, I want a task board showing each agent's current assignment, priority, and completion status so that I can track project progress.
- As the Board, I want to approve or reject proposals submitted by the CEO before they are executed so that I maintain governance over major decisions.
- As the Board, I want the CEO's conversation history to persist across server restarts so that I can continue an in-progress conversation after a reboot.

**Nice to Have (P2)**

- As the Board, I want to filter the activity log by agent ID or department so that I can focus on a specific team's activity.
- As the Board, I want to see a history of all directives I have issued with their current status so that I can audit what was dispatched.
- As the Board, I want a company summary card (total agents, active count, directives processed today) so that I have a snapshot without scrolling through the full chart.

---

## 5. Functional Requirements

**Backend**
1. The system shall expose a FastAPI HTTP server on port 8000 with CORS enabled for localhost:5173.
2. The system shall provide a `POST /chat/ceo` endpoint that accepts a natural-language message and `thread_id`, and returns an SSE stream of CEO response tokens.
3. The CEO shall use LangGraph `interrupt()` to pause graph execution and present a clarifying question to the Board before distributing any directive.
4. The CEO shall continue asking clarifying questions (up to 5 turns) until it has sufficient context, then route to directive distribution.
5. The CEO shall use `AsyncSqliteSaver` as its checkpointer, keyed by `thread_id`, persisting conversation state to `lazy_pie.db`.
6. The system shall provide a `GET /stream/agents` SSE endpoint that pushes the full agent status snapshot every 2 seconds.
7. `BaseAgent.execute_task()` shall write the agent's new state (`IDLE/ACTIVE/BUSY/ERROR`) and `last_active_at` to the `agents` table in SQLite within 100ms of the state transition.
8. The system shall provide a `GET /stream/logs` SSE endpoint that pushes new `agent_events` rows within 1 second of insertion.
9. The system shall provide a `GET /tasks` endpoint returning a JSON list of current task assignments per agent.
10. The system shall provide a `GET /agents/tree` endpoint returning the full agent hierarchy as a nested JSON tree for org chart rendering.
11. The system shall provide a `POST /directives` endpoint to create a new directive from the Board.
12. The system shall provide a `POST /directives/{id}/approve` endpoint to approve or reject a pending directive, persisting the result to the `directives` table.
13. The system shall enable SQLite WAL mode (`PRAGMA journal_mode=WAL`) on startup to prevent write lock contention.
14. The system shall start and return valid responses on all endpoints even when Ollama is offline (graceful degradation: return error message in SSE stream, not server crash).
15. Each project idea shall be assigned a unique `thread_id` (UUID generated by the frontend on "New Project"); the CEO graph shall use this as the checkpointer key.
16. If the operator submits a new idea while the CEO is mid-clarification on another, the new idea shall be placed in a `pending_directives` queue; the CEO shall process it after the current loop completes.
17. A cleanup routine shall delete `agent_events` rows beyond the newest 10,000, running at server startup and every 6 hours thereafter.

**Frontend**
15. The React + Vite frontend shall run on port 5173 and communicate with the FastAPI backend on port 8000.
16. The frontend shall render an interactive org chart using `react-d3-tree` with custom node cards showing: agent name, role, department, status badge (colour-coded), and current task title.
17. The org chart node status badges shall update within 3 seconds of an agent state change reaching the `GET /stream/agents` SSE endpoint.
18. The org chart shall support pan and zoom.
19. The CEO chat panel shall display streaming token output character-by-character as it is received from the SSE stream.
20. The CEO chat panel shall clearly distinguish between Board messages and CEO messages visually.
21. The activity log panel shall display the last 100 entries with timestamp, agent ID, and message, newest at the top.
22. All SSE streams in the frontend shall auto-reconnect with exponential backoff (max 30 seconds) if the connection drops.

---

## 6. Non-Functional Requirements

- **Performance:** SSE polling endpoints must respond within 100ms server-side; CEO chat first token must appear within 3 seconds on local Ollama with `gemma4:e2b`; org chart must render 50 nodes without jank on a mid-range laptop.
- **Reliability:** Server must not crash if Ollama is unreachable; all SSE streams must auto-reconnect; CEO conversation history must survive server restart.
- **Security:** No authentication required (localhost-only tool); no credentials stored in frontend; no external network calls except to Ollama at `localhost:11434`.
- **Scalability:** Must handle 50 agents writing state to SQLite concurrently without deadlocks; SQLite WAL mode is the mitigation — no horizontal scale required.

---

## 7. Technical Approach

- **Backend:** New `api/` directory with `api/main.py` (FastAPI app), `api/routers/` (chat, agents, tasks, directives), `api/sse.py` (SSE helpers). Mounts alongside existing `agents/`, `db/`, `services/` packages.
- **Frontend:** New `dashboard/` directory. React + Vite scaffold. `react-d3-tree` for org chart. Tailwind CSS + **shadcn/ui** for components (pairs cleanly with Vite+Tailwind, provides accessible primitives for chat, cards, badges). Three-panel layout: left = CEO chat, centre = org chart, right = activity log + task board.
- **Database:** Existing `lazy_pie.db` (SQLite). WAL mode enabled at startup. Two schema changes (see Section 8). No migration framework — `db/schema.py` updated and `init_db()` re-run.
- **Agents involved:** `CEOAgent` (upgrade checkpointer + add conversational graph nodes), `BaseAgent` (add DB state persistence on state change).
- **Models:** CEO chat uses `gemma4:e2b` via `ModelRouter` (TaskType.CHAT). Fallback to `gpt-4` if `prefer_cloud=True` and Ollama quality is insufficient.

---

## 8. Data Model Changes

**New table: `agent_events`**
```sql
CREATE TABLE agent_events (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id    TEXT NOT NULL,
    event_type  TEXT NOT NULL,  -- 'state_change' | 'task_start' | 'task_complete' | 'llm_output' | 'error'
    message     TEXT NOT NULL,
    metadata    JSON DEFAULT '{}',
    timestamp   DATETIME DEFAULT (datetime('now'))
);
CREATE INDEX idx_agent_events_agent_id ON agent_events(agent_id);
CREATE INDEX idx_agent_events_timestamp ON agent_events(timestamp);
```

**Modify table: `agents`**
```sql
ALTER TABLE agents ADD COLUMN current_task_id INTEGER REFERENCES directives(id);
ALTER TABLE agents ADD COLUMN last_active_at DATETIME;
```

**Startup pragma:**
```sql
PRAGMA journal_mode=WAL;
```

---

## 9. API Changes

| Method | Path | Description | Response |
|--------|------|-------------|----------|
| POST | `/chat/ceo` | Send message to CEO; returns SSE token stream | `text/event-stream` |
| GET | `/stream/agents` | SSE: agent status snapshot every 2s | `text/event-stream` |
| GET | `/stream/logs` | SSE: new `agent_events` rows in real-time | `text/event-stream` |
| GET | `/agents/tree` | Nested agent hierarchy JSON for org chart | `application/json` |
| GET | `/tasks` | Current task per agent | `application/json` |
| GET | `/company/status` | Summary stats (total agents, active, directives today) | `application/json` |
| POST | `/directives` | Create directive from Board | `application/json` |
| POST | `/directives/{id}/approve` | Approve or reject pending directive | `application/json` |

**POST `/chat/ceo` request body:**
```json
{ "message": "build a bakery website", "thread_id": "session-abc123" }
```

**GET `/stream/agents` event format:**
```
data: [{"agent_id": "ceo", "status": "active", "current_task": "clarifying directive"}, ...]
```

---

## 10. Acceptance Criteria

- [ ] `POST /chat/ceo` with message "build a website for a bakery" returns the first SSE token within 3 seconds on local Ollama.
- [ ] The CEO asks at least one clarifying question before any directive is created in the `directives` table.
- [ ] After server restart, `POST /chat/ceo` with the same `thread_id` continues the previous conversation (CEO references prior context).
- [ ] `GET /stream/agents` delivers a new SSE event every 2 ±0.5 seconds with a valid JSON array of agent statuses.
- [ ] The org chart renders nodes for CEO, CTO, CFO, and CRO on first page load with correct hierarchy.
- [ ] When an agent's `status` column is updated in the DB, its org chart status badge changes colour within 3 seconds.
- [ ] `GET /stream/logs` delivers a new event within 1 second of a row being inserted into `agent_events`.
- [ ] `GET /tasks` returns a non-empty list when at least one agent has an active task.
- [ ] If the SSE connection drops, the frontend reconnects and resumes receiving events within 30 seconds.
- [ ] When Ollama is offline, `POST /chat/ceo` returns an SSE event with an error message instead of a 500 crash.
- [ ] `POST /directives/{id}/approve` with `{"approved": true}` updates the directive `status` to `"approved"` in the DB.

---

## 11. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Ollama `gemma4:e2b` produces low-quality CEO clarifying questions | Medium | High | Engineer detailed system prompt; add `prefer_cloud=True` flag to route to `gpt-4` fallback when quality is insufficient |
| `react-d3-tree` full-tree re-render on `dataKey` change causes flicker for 50 nodes | Medium | Low | Diff agent statuses before triggering `dataKey` change; only update when at least one status has changed |
| SQLite WAL lock contention under 50 concurrent agent state writes | Low | Medium | WAL mode + `check_same_thread=False` + async write queue in `BaseAgent` if contention is observed |
| CEO `thread_id` collision: two browser tabs sharing the same checkpointer thread | Low | High | Generate UUID `thread_id` on dashboard load; store in `sessionStorage`, not `localStorage` |
| `AsyncSqliteSaver` not available in installed `langgraph` version | Low | Medium | Pin `langgraph-checkpoint-sqlite>=1.0` in `pyproject.toml`; fallback to `MemorySaver` with warning |

---

## 12. Success Metrics

- **Metric 1 (Core loop):** Operator completes a full Board→CEO→Directive flow (idea typed → clarifying questions answered → directive visible in DB) without touching the terminal. Target: achievable on first use.
- **Metric 2 (Visibility):** All 50 agent status badges are visible on the org chart within 10 seconds of server start.
- **Metric 3 (Live data):** Activity log shows real agent events (not mock data) within 30 seconds of a directive being issued.
- **Metric 4 (Reliability):** Server runs for 1 hour with agents processing tasks without a crash or SSE stream failure.

---

## 13. Open Questions

- [x] **thread_id scope:** One `thread_id` per project idea — each new project starts a fresh CEO conversation. The frontend generates a new UUID when the operator clicks "New Project". Prior conversations remain queryable by `thread_id` for audit purposes.
- [x] **Concurrent idea handling:** Queue — if the operator submits a new idea while the CEO is mid-clarification, it is held in a `pending_directives` queue and the CEO processes it after the current clarification loop completes.
- [x] **`agent_events` retention:** Rolling cap of 10,000 rows. A cleanup job (run on server startup and every 6 hours) deletes rows beyond the newest 10,000. Provides sufficient audit depth without unbounded DB growth.
- [x] **Frontend styling:** shadcn/ui + Tailwind CSS. shadcn/ui provides accessible, unstyled-by-default components (Button, Badge, Card, ScrollArea) that integrate cleanly with Vite+Tailwind and don't impose a visual framework.
