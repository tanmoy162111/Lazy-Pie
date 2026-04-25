# Issues: Lazy Pie Dashboard
**Generated:** 2026-04-24
**Source PRD:** docs/prd-lazy-pie-dashboard.md

---

## Out-of-Scope Guard (do not create issues for these)
- Agent configuration editing (system prompts, model assignments)
- Multi-user access or authentication
- Mobile-responsive design
- Billing / cost-per-token tracking
- Drag-and-drop agent topology builder
- External deployment / cloud hosting
- Email or Slack notifications

---

## Issue #1: Add agent_events table, agent columns, and WAL mode to SQLite schema

**Type:** chore
**Priority:** P0
**Estimate:** 2 story points
**Labels:** database, backend
**Depends on:** —
**Blocks:** #2, #4, #6, #7, #8

### Description
The dashboard requires two schema additions and a startup pragma before any API work can begin. The `agent_events` table stores the activity log; two new columns on `agents` (`current_task_id`, `last_active_at`) enable live task tracking; WAL mode prevents write-lock contention when multiple agents write concurrently.

### Acceptance Criteria
- [ ] Given the server starts, when `init_db()` runs, then the `agent_events` table exists with columns: `id`, `agent_id`, `event_type`, `message`, `metadata` (JSON), `timestamp`.
- [ ] Given the `agents` table, when schema migrations run, then columns `current_task_id` (FK → directives.id, nullable) and `last_active_at` (DATETIME, nullable) exist.
- [ ] Given the DB engine is created at startup, when a query is issued, then `PRAGMA journal_mode` returns `wal`.
- [ ] Given `agent_events` has 10,001 rows, when the cleanup routine runs, then only the 10,000 most recent rows remain.

### Technical Notes
- Modify `db/schema.py`: add `AgentEvent` SQLAlchemy model; add two columns to `Agent` model
- Add `init_db()` pragma: `engine.execute("PRAGMA journal_mode=WAL")` (use `with engine.connect() as conn`)
- Add cleanup function `prune_agent_events(session, max_rows=10_000)` — subquery delete keeping newest N rows
- Schedule `prune_agent_events` in `api/main.py` at startup + every 6h via `asyncio` background task

### Test Requirements
- Unit tests: yes — test `prune_agent_events` deletes rows beyond 10,000; test `AgentEvent` model instantiation
- Integration tests: yes — test `init_db()` creates `agent_events` table; verify WAL mode pragma applied
- E2E tests: no

---

## Issue #2: Persist agent state transitions to SQLite in BaseAgent

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend, agent
**Depends on:** #1
**Blocks:** #6, #7

### Description
Currently, `BaseAgent.execute_task()` only updates in-memory state. The dashboard needs to read live agent status from SQLite. This issue wires every state transition (`IDLE → BUSY → IDLE/ERROR`) and task assignment into the `agents` table so the SSE polling endpoint has real data.

### Acceptance Criteria
- [ ] Given an agent calls `execute_task()`, when the task starts, then the agent's `status` column in the `agents` table is `busy` and `last_active_at` is updated within 100ms.
- [ ] Given an agent completes a task successfully, when `execute_task()` returns, then `status` is `idle` in the DB.
- [ ] Given an agent task raises an exception, when `execute_task()` catches it, then `status` is `error` in the DB.
- [ ] Given any state transition, when it occurs, then a row is inserted into `agent_events` with `event_type='state_change'` and the new status in `message`.

### Technical Notes
- Modify `agents/base.py`: `BaseAgent.__init__` accepts optional `session_factory`
- Add private `_persist_state(new_state)` method: updates `agents.status` + `agents.last_active_at`; inserts `agent_events` row
- Call `_persist_state` at start and end of `execute_task()`
- `session_factory` passed down from `agents/main.py` at agent creation time
- Use `check_same_thread=False` on SQLite engine (already needed for async)

### Test Requirements
- Unit tests: yes — mock `session_factory`; verify `_persist_state` called with correct states on task start/complete/error
- Integration tests: yes — run `execute_task()` against real SQLite; assert DB rows updated correctly
- E2E tests: no

---

## Issue #3: Scaffold FastAPI server with CORS, routers, and dependency injection

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend, infra
**Depends on:** —
**Blocks:** #5, #6, #7, #8

### Description
No HTTP server exists in the project. This issue creates the `api/` package with `FastAPI` app, CORS config, router mounts, shared DB session dependency, and a `uvicorn` entrypoint. This is the foundation every other backend issue builds on.

### Acceptance Criteria
- [ ] Given `python -m api.main`, when the server starts, then `GET http://localhost:8000/health` returns `{"status": "ok"}` within 2 seconds.
- [ ] Given a request from `http://localhost:5173`, when CORS headers are checked, then `Access-Control-Allow-Origin: http://localhost:5173` is present in the response.
- [ ] Given Ollama is offline, when any endpoint is called, then the server returns a structured JSON error (not a 500 traceback crash).
- [ ] Given the server starts, when `init_db()` runs on startup, then the SQLite WAL pragma is applied (delegates to #1's `init_db`).

### Technical Notes
- Create `api/__init__.py`, `api/main.py`, `api/deps.py` (DB session dep), `api/routers/` directory
- `api/main.py`: `FastAPI()` app, `CORSMiddleware` for `localhost:5173`, `@app.on_event("startup")` for `init_db()` + background tasks
- `api/deps.py`: `get_db()` generator yielding SQLAlchemy session
- Add to `pyproject.toml`: `fastapi>=0.115`, `uvicorn[standard]>=0.30`, `sse-starlette>=2.1`, `langgraph-checkpoint-sqlite>=1.0`
- Add `__main__` entry: `uvicorn api.main:app --port 8000 --reload`

### Test Requirements
- Unit tests: yes — test health endpoint returns 200; test CORS headers present
- Integration tests: yes — test server startup with real DB; verify `init_db()` called
- E2E tests: no

---

## Issue #4: Upgrade CEOAgent checkpointer from MemorySaver to AsyncSqliteSaver

**Type:** feature
**Priority:** P1
**Estimate:** 2 story points
**Labels:** backend, agent
**Depends on:** #1
**Blocks:** #5

### Description
`CEOAgent` uses `MemorySaver`, which loses all conversation history on server restart. Replacing it with `AsyncSqliteSaver` (from `langgraph-checkpoint-sqlite`) persists the CEO's conversation state in `lazy_pie.db`, keyed by `thread_id`, enabling the Board to resume conversations after a reboot.

### Acceptance Criteria
- [ ] Given the server restarts, when `POST /chat/ceo` is called with the same `thread_id`, then the CEO's response references context from the previous session.
- [ ] Given `AsyncSqliteSaver` is initialised, when the checkpointer writes, then a `checkpoints` table is visible in `lazy_pie.db`.
- [ ] Given `langgraph-checkpoint-sqlite` is not installed, when the server starts, then it logs a warning and falls back to `MemorySaver` rather than crashing.

### Technical Notes
- Modify `agents/ceo.py`: replace `MemorySaver` import with `langgraph_checkpoint_sqlite.AsyncSqliteSaver`
- `create_ceo_agent(session_factory, db_path)` — pass `db_path` for the saver
- Wrap in try/except `ImportError` — fallback to `MemorySaver` with `logger.warning`
- `AsyncSqliteSaver` uses the same `lazy_pie.db` file as the main schema

### Test Requirements
- Unit tests: yes — test fallback to `MemorySaver` when import fails
- Integration tests: yes — create CEOAgent with `AsyncSqliteSaver`; restart and verify checkpoint table populated
- E2E tests: no

---

## Issue #5: Implement CEO conversational graph with interrupt() clarification loop

**Type:** feature
**Priority:** P0
**Estimate:** 5 story points
**Labels:** backend, agent
**Depends on:** #3, #4
**Blocks:** #10

### Description
The CEO currently only accepts structured `Task` objects. This issue adds a conversational LangGraph subgraph to `CEOAgent` that: receives natural language from the Board, uses `interrupt()` to ask up to 5 clarifying questions, then routes to directive distribution once it has sufficient context. This is the core of the "talk to your CEO" feature.

### Acceptance Criteria
- [ ] Given `POST /chat/ceo` with `{"message": "build a bakery website", "thread_id": "abc"}`, when the CEO processes it, then the SSE stream returns a clarifying question token within 3 seconds.
- [ ] Given the CEO has asked fewer than 5 clarifying questions, when the Board responds, then the CEO continues clarifying or distributes the directive if context is sufficient.
- [ ] Given the CEO has asked 5 clarifying questions, when the Board sends the 5th answer, then the CEO routes to `_distribute_directive()` regardless.
- [ ] Given `POST /chat/ceo` is called while a previous clarification is mid-flight on another `thread_id`, when the new message arrives, then it is queued and processed after the active clarification completes.
- [ ] Given Ollama is offline, when `POST /chat/ceo` is called, then the SSE stream emits `data: {"error": "Ollama unavailable"}` and does not raise an unhandled exception.

### Technical Notes
- Add new LangGraph nodes to `agents/ceo.py`: `receive_idea`, `clarify`, `should_clarify` (conditional edge), `distribute`
- `clarify` node calls `interrupt(clarifying_question)` — execution pauses; frontend resumes with `Command(resume=user_answer)`
- `should_clarify`: returns `"clarify"` if turns < 5 and context insufficient; else `"distribute"`
- `distribute` node calls existing `_distribute_directive()` and writes to `directives` table
- `pending_directives` queue: `asyncio.Queue` in `api/main.py`; worker coroutine processes one at a time
- CEO system prompt in `CEOSystemPrompt.SYSTEM_PROMPT` — extend with grill-me style clarification instructions
- `POST /chat/ceo` endpoint (in `api/routers/chat.py`): streams `astream_events(version="v2")` tokens via SSE; handles `interrupt` events by relaying question to client

### Test Requirements
- Unit tests: yes — test `should_clarify` routing logic; test clarification loop exits after 5 turns
- Integration tests: yes — full end-to-end: POST idea → assert clarifying question returned; POST answer → assert directive created in DB after sufficient context
- E2E tests: no (covered by integration tests)

---

## Issue #6: Implement agent monitoring SSE and hierarchy REST endpoints

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend
**Depends on:** #1, #2, #3
**Blocks:** #11, #13, #14

### Description
Four read endpoints that feed the org chart, task board, and company summary card: a live SSE stream of agent statuses (polling SQLite every 2s), a static JSON hierarchy tree, the current task list, and a summary stats endpoint. All are read-only and have no side effects.

### Acceptance Criteria
- [ ] Given `GET /stream/agents` is connected, when 2 seconds elapse, then a new SSE event arrives containing a JSON array of all agents with `agent_id`, `status`, `current_task_id`, and `last_active_at`.
- [ ] Given `GET /agents/tree`, when called, then the response is a valid nested JSON tree with CEO at root and correct parent–child relationships matching the `agents` table hierarchy.
- [ ] Given `GET /tasks`, when at least one agent has `status = 'busy'`, then the response includes that agent's `agent_id` and task details.
- [ ] Given `GET /company/status`, when called, then the response includes `total_agents`, `active_count`, and `directives_today` as integers.
- [ ] Given any monitoring endpoint, when the DB has no agents, then it returns an empty array (not a 500 error).

### Technical Notes
- Create `api/routers/agents.py`: mount at `/agents` and `/stream`
- `GET /stream/agents`: `async def generator()` — query `agents` table every 2s, `yield f"data: {json}\n\n"`; return `StreamingResponse`
- `GET /agents/tree`: recursive query building nested dict from `agents.manager_id` FK
- `GET /tasks`: join `agents` + `directives` on `current_task_id`
- `GET /company/status`: aggregate queries — `COUNT(*)`, `COUNT(*) WHERE status='active'`, today's directives
- Agent status diff optimisation: only push SSE event when at least one status has changed since last push

### Test Requirements
- Unit tests: yes — test hierarchy tree builder with mock data; test status diff logic
- Integration tests: yes — seed agents table; assert `/agents/tree` returns correct nesting; assert `/stream/agents` delivers event within 2.5s
- E2E tests: no

---

## Issue #7: Implement activity log SSE endpoint and 10k-row cleanup

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend, database
**Depends on:** #1, #2, #3
**Blocks:** #12

### Description
`GET /stream/logs` pushes new `agent_events` rows to the dashboard in real-time. It polls for rows inserted since the last event ID, enabling the activity log panel to display what agents are doing without any terminal access.

### Acceptance Criteria
- [ ] Given `GET /stream/logs` is connected and an `agent_events` row is inserted, when up to 1 second elapses, then the SSE stream delivers an event containing `agent_id`, `event_type`, `message`, and `timestamp`.
- [ ] Given the stream reconnects with `Last-Event-ID: N`, when events are queried, then only rows with `id > N` are returned (no duplicate events).
- [ ] Given the `agent_events` table has 10,001 rows, when the cleanup routine fires (startup or 6h interval), then only 10,000 rows remain and the deleted rows are the oldest.
- [ ] Given no events have been inserted in 15 seconds, when the SSE connection is open, then a keep-alive comment (`": keep-alive\n\n"`) is sent to prevent timeout.

### Technical Notes
- Create `api/routers/logs.py`
- Poll `agent_events WHERE id > last_seen_id` every 500ms
- Use `Last-Event-ID` header to support reconnect without replay
- Keep-alive: `yield ": keep-alive\n\n"` every 15s if no new events
- Cleanup: already defined in #1's `prune_agent_events`; schedule in `api/main.py` startup

### Test Requirements
- Unit tests: yes — test `Last-Event-ID` query filters correctly; test keep-alive fires after 15s idle
- Integration tests: yes — insert `agent_events` row; assert SSE delivers it within 1s
- E2E tests: no

---

## Issue #8: Implement directive management endpoints and pending queue

**Type:** feature
**Priority:** P1
**Estimate:** 3 story points
**Labels:** backend
**Depends on:** #1, #3
**Blocks:** #10, #14

### Description
Two endpoints for the Board to create directives and approve/reject proposals, plus the `asyncio.Queue` that serialises concurrent CEO clarification sessions. Together these enable governance: the Board submits ideas and approves outcomes without touching the DB directly.

### Acceptance Criteria
- [ ] Given `POST /directives` with `{"content": "Build a landing page", "thread_id": "abc"}`, when processed, then a row is created in the `directives` table with `status = 'pending'` and the `thread_id` is enqueued for CEO processing.
- [ ] Given a directive is mid-clarification and `POST /directives` is called again, when the second request arrives, then it is queued and not processed until the first clarification loop completes.
- [ ] Given `POST /directives/{id}/approve` with `{"approved": true}`, when processed, then the directive's `status` is updated to `"approved"` in the DB and a 200 response is returned.
- [ ] Given `POST /directives/{id}/approve` with `{"approved": false}`, when processed, then `status` is `"cancelled"` and a 200 response is returned.
- [ ] Given `POST /directives/{id}/approve` with a non-existent `id`, when processed, then a 404 response is returned.

### Technical Notes
- Create `api/routers/directives.py`
- `pending_directives: asyncio.Queue` — singleton in `api/main.py`, injected via `Depends`
- `POST /directives`: insert DB row → enqueue `thread_id`; worker coroutine (`process_directive_queue`) picks from queue and calls `ceo.chat()`
- `POST /directives/{id}/approve`: simple DB update — no queue interaction
- Pydantic request models: `DirectiveCreate(content: str, thread_id: str)`, `ApprovalRequest(approved: bool)`

### Test Requirements
- Unit tests: yes — test queue serialisation (second enqueue waits); test 404 on unknown directive ID
- Integration tests: yes — POST directive → assert DB row created; POST approve → assert status updated
- E2E tests: no

---

## Issue #9: Scaffold React + Vite + Tailwind + shadcn/ui frontend with SSE reconnect hook

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** frontend, infra
**Depends on:** —
**Blocks:** #10, #11, #12, #13, #14

### Description
No frontend exists. This issue creates the `dashboard/` directory with a working Vite+React scaffold, Tailwind CSS, shadcn/ui initialised, a three-panel layout shell, and a reusable `useSSE` hook that auto-reconnects with exponential backoff. All subsequent frontend issues build on this scaffold.

### Acceptance Criteria
- [ ] Given `npm run dev` in `dashboard/`, when the server starts, then `http://localhost:5173` returns a page with three visible panels (CEO Chat | Org Chart | Log/Tasks) without console errors.
- [ ] Given the backend is not running, when the frontend loads, then no unhandled JS errors appear in the console.
- [ ] Given a `useSSE(url)` hook call where the SSE connection drops, when the hook detects disconnection, then it reconnects using exponential backoff starting at 1s and capping at 30s.
- [ ] Given `npm run build`, when the build completes, then no TypeScript errors are reported.

### Technical Notes
- `npm create vite@latest dashboard -- --template react-ts`
- Install: `tailwindcss`, `postcss`, `autoprefixer`, `@radix-ui/react-*` (via shadcn/ui CLI)
- `npx shadcn-ui@latest init` — configure for the project
- Three-panel CSS grid layout: `grid-cols-[380px_1fr_360px]`, full viewport height
- `useSSE(url: string, onMessage: (data: string) => void)` hook in `dashboard/src/hooks/useSSE.ts`:
  - Uses `EventSource` API
  - On `onerror`: exponential backoff (1s → 2s → 4s … 30s cap)
  - Returns `{ connected: boolean, lastEventId: string }`
- Proxy config in `vite.config.ts`: `/api` → `http://localhost:8000` (avoids CORS in dev)

### Test Requirements
- Unit tests: yes — test `useSSE` hook reconnect backoff logic (use vitest + `@testing-library/react`)
- Integration tests: no
- E2E tests: no

---

## Issue #10: Build CEO chat panel with streaming token display and New Project flow

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** frontend
**Depends on:** #5, #8, #9
**Blocks:** —

### Description
The left panel of the dashboard. The Board types a project idea, the CEO responds with clarifying questions token-by-token, and the conversation continues until a directive is distributed. Each new project generates a UUID `thread_id` stored in `sessionStorage`. The panel visually distinguishes Board messages from CEO messages.

### Acceptance Criteria
- [ ] Given the Board types a message and submits, when the SSE stream begins, then CEO response tokens appear character-by-character in the chat panel within 3 seconds.
- [ ] Given the CEO is mid-response, when the Board submits another message, then the new message is visually queued (shown as pending) and not sent until the current response completes.
- [ ] Given the Board clicks "New Project", when a new conversation starts, then a new UUID `thread_id` is generated and stored in `sessionStorage`; prior conversation is not lost.
- [ ] Given CEO and Board messages are both present, when the panel renders, then Board messages are right-aligned and CEO messages are left-aligned with distinct background colours.
- [ ] Given Ollama returns an error SSE event, when it is received, then a visible error message is displayed in the chat panel (not a blank or frozen UI).

### Technical Notes
- Component: `dashboard/src/components/CEOChat.tsx`
- State: `messages: Message[]`, `isStreaming: boolean`, `threadId: string` (UUID from `crypto.randomUUID()`)
- On submit: `POST /api/directives` → opens SSE to `/api/chat/ceo` with `thread_id`
- SSE events: accumulate tokens into the last assistant message; on `[DONE]` event, mark streaming complete
- New Project: call `crypto.randomUUID()`; `sessionStorage.setItem('thread_id', uuid)`; clear messages
- shadcn/ui: `ScrollArea` for message list, `Input` + `Button` for compose

### Test Requirements
- Unit tests: yes — test UUID generation on new project; test message accumulation from SSE tokens
- Integration tests: no
- E2E tests: yes — user types idea → assert clarifying question appears in panel

---

## Issue #11: Build agent org chart with react-d3-tree, custom node cards, and live status badges

**Type:** feature
**Priority:** P0
**Estimate:** 5 story points
**Labels:** frontend
**Depends on:** #6, #9
**Blocks:** —

### Description
The centre panel. An interactive org chart showing the full 50-agent hierarchy using `react-d3-tree`. Each node is a custom card rendered via `renderCustomNodeElement` showing agent name, role, department, a colour-coded status badge (active=green, busy=amber, idle=grey, error=red), and current task title. Status badges update live from the `GET /stream/agents` SSE stream within 3 seconds.

### Acceptance Criteria
- [ ] Given `GET /agents/tree` responds, when the page loads, then the org chart renders with CEO at root, CTO/CFO/CRO as children, and their subordinates visible on expand.
- [ ] Given an agent's `status` changes in the DB, when the `/stream/agents` SSE delivers the update, then the corresponding node's badge colour changes within 3 seconds.
- [ ] Given the user pinches or scroll-zooms, when the gesture is applied, then the chart scales without breaking node layout.
- [ ] Given 50 nodes are rendered, when the chart updates a single node's status, then no visible full-tree flicker occurs (diff before triggering `dataKey` change).
- [ ] Given a node is clicked, when the click handler fires, then a tooltip or detail drawer shows agent ID, role, model preference, and task history.

### Technical Notes
- Component: `dashboard/src/components/OrgChart.tsx`
- `npm install react-d3-tree`
- Initial data: `GET /api/agents/tree` — transform response to `RawNodeDatum` shape (`name`, `attributes`, `children`)
- Live updates: `useSSE('/api/stream/agents')` → merge status into tree state; use `dataKey={lastChangedAt}` only when status diff detected
- `renderCustomNodeElement`: return custom `AgentNode` JSX (shadcn/ui `Card` with `Badge` for status)
- Badge colours: `active` = green-500, `busy` = amber-400, `idle` = slate-300, `error` = red-500
- Pan/zoom: `react-d3-tree` built-in (`zoom`, `translate` props)
- Detail drawer: shadcn/ui `Sheet` component, open on node click

### Test Requirements
- Unit tests: yes — test tree data transformer (API response → RawNodeDatum); test status diff logic (no `dataKey` change if statuses unchanged)
- Integration tests: no
- E2E tests: yes — load dashboard; assert CEO node visible; change agent status in DB; assert badge colour updates

---

## Issue #12: Build activity log panel with SSE stream and department filter

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** frontend
**Depends on:** #6, #7, #9
**Blocks:** —

### Description
The right panel's upper half. Streams `agent_events` rows in real-time via `GET /stream/logs`, displaying the last 100 entries newest-first. Includes a department/agent filter dropdown so the Board can focus on a specific team. Auto-reconnects if the stream drops.

### Acceptance Criteria
- [ ] Given `GET /stream/logs` delivers a new event, when the panel receives it, then the new log entry appears at the top of the list within 1 second.
- [ ] Given more than 100 entries are in the panel, when a new entry arrives, then the oldest entry is removed (rolling window of 100).
- [ ] Given the filter dropdown is set to "Engineering", when events arrive, then only events from engineering agents are shown.
- [ ] Given the SSE connection drops, when reconnection occurs, then the panel resumes without duplicating already-displayed entries (using `Last-Event-ID`).

### Technical Notes
- Component: `dashboard/src/components/ActivityLog.tsx`
- `useSSE('/api/stream/logs', { lastEventId })` — pass `Last-Event-ID` header on reconnect
- State: `entries: LogEntry[]` capped at 100 (unshift + slice)
- Filter: dropdown populated from unique `agent_id` values seen in stream; filter applied client-side
- shadcn/ui: `ScrollArea` for log list, `Select` for filter, `Badge` for event type

### Test Requirements
- Unit tests: yes — test rolling 100-entry cap; test client-side filter logic
- Integration tests: no
- E2E tests: no

---

## Issue #13: Build task board panel showing per-agent task assignments

**Type:** feature
**Priority:** P1
**Estimate:** 2 story points
**Labels:** frontend
**Depends on:** #6, #9
**Blocks:** —

### Description
The right panel's lower half (or a tab). Displays current task assignments per agent — agent name, task title, priority, and status — polled from `GET /tasks` every 5 seconds. Gives the Board a project progress view without reading the database.

### Acceptance Criteria
- [ ] Given `GET /tasks` returns task assignments, when the panel renders, then each active task is shown as a card with agent name, task title, priority badge, and status.
- [ ] Given a task's status changes from `in_progress` to `completed`, when the panel refreshes (within 5 seconds), then the task card updates to show `completed`.
- [ ] Given no agents have active tasks, when the panel renders, then a "No active tasks" placeholder is shown (not an empty screen).

### Technical Notes
- Component: `dashboard/src/components/TaskBoard.tsx`
- Poll `GET /api/tasks` every 5s using `setInterval` in `useEffect`
- Group tasks by department for visual clarity
- shadcn/ui: `Card` per task, `Badge` for priority (P0=red, P1=amber, P2=slate)

### Test Requirements
- Unit tests: yes — test task grouping by department; test empty state renders correctly
- Integration tests: no
- E2E tests: no

---

## Issue #14: Build directive approval UI and company summary card

**Type:** feature
**Priority:** P1
**Estimate:** 2 story points
**Labels:** frontend
**Depends on:** #8, #9
**Blocks:** —

### Description
Two small P1 features that complete the governance layer. The approval UI surfaces pending directives needing Board sign-off with approve/reject buttons. The company summary card shows total agents, active count, and directives processed today — a quick-glance health indicator.

### Acceptance Criteria
- [ ] Given a directive has `status = 'pending_approval'`, when the Board opens the dashboard, then it appears in the approval queue with title and summary.
- [ ] Given the Board clicks "Approve", when `POST /directives/{id}/approve` succeeds, then the directive is removed from the queue and a success toast is shown.
- [ ] Given the Board clicks "Reject", when the request succeeds, then the directive is removed from the queue with a rejection toast.
- [ ] Given `GET /company/status` responds, when the summary card renders, then `total_agents`, `active_count`, and `directives_today` are displayed as integers.

### Technical Notes
- Component: `dashboard/src/components/ApprovalQueue.tsx` + `dashboard/src/components/SummaryCard.tsx`
- `ApprovalQueue`: poll `GET /api/directives?status=pending_approval` every 10s; render list of shadcn/ui `Card` items with approve/reject `Button`
- `SummaryCard`: poll `GET /api/company/status` every 10s; render three stat tiles
- shadcn/ui `toast` for success/failure feedback

### Test Requirements
- Unit tests: yes — test approve/reject button handlers call correct endpoints; test summary card renders correct stat values
- Integration tests: no
- E2E tests: no

---

## Dependency Graph

```
Phase 1 — Foundation (run in parallel)
  #1  DB schema + WAL + cleanup
  #3  FastAPI server scaffold
  #9  React + Vite + shadcn/ui scaffold

Phase 2 — Core Backend (after Phase 1)
  #2  BaseAgent DB persistence     (requires #1)
  #4  AsyncSqliteSaver CEO upgrade  (requires #1, #3)
  #8  Directive endpoints + queue   (requires #1, #3)

Phase 3 — APIs + CEO Graph (after Phase 2)
  #5  CEO conversational graph      (requires #3, #4)
  #6  Agent monitoring endpoints    (requires #1, #2, #3)
  #7  Activity log SSE + cleanup    (requires #1, #2, #3)

Phase 4 — Frontend Features (after Phase 3; can run in parallel per panel)
  #10  CEO chat panel               (requires #5, #8, #9)
  #11  Agent org chart              (requires #6, #9)
  #12  Activity log panel           (requires #6, #7, #9)
  #13  Task board panel             (requires #6, #9)
  #14  Directive approval + summary (requires #8, #9)
```

---

## Summary

| Metric | Value |
|---|---|
| Total issues | 14 |
| P0 issues (blockers) | 9 |
| P1 issues | 5 |
| P2 issues | 0 |
| Total phases | 4 |
| Total estimated points | 33 |
| Issues pushed to GitHub | pending approval |
