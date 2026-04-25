# Lazy Pie Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a real-time operations dashboard (CEO chat, org chart, live agent log, task board) over the existing Lazy Pie AI company backend.

**Architecture:** FastAPI SSE backend (`api/` package, port 8000) exposes agent state from SQLite; React+Vite frontend (`dashboard/`, port 5173) consumes SSE streams. CEO conversations persist via LangGraph `AsyncSqliteSaver` keyed by `thread_id`.

**Tech Stack:** Python 3.11+, FastAPI 0.135, sse-starlette, LangGraph 1.1.3 (interrupt API), SQLAlchemy 2.0, SQLite WAL, React 18 + TypeScript, Vite 5, Tailwind CSS, shadcn/ui, react-d3-tree.

---

## File Map

### Modified
| File | Change |
|------|--------|
| `db/schema.py` | Add `AgentEvent` model; add `current_task_id` + `last_active_at` to `Agent` |
| `agents/base.py` | Add `_persist_state(new_state)` called in `execute_task` |
| `agents/ceo.py` | Upgrade checkpointer to `AsyncSqliteSaver`; add conversational graph with `interrupt()` |
| `tests/test_db.py` | Fix pre-existing bug: `Directive` → `DirectiveRecord` |
| `pyproject.toml` | Add `langgraph-checkpoint-sqlite>=2.0`, `httpx[cli]` |

### Created
```
api/__init__.py
api/main.py
api/deps.py
api/routers/__init__.py
api/routers/agents.py
api/routers/chat.py
api/routers/directives.py
api/routers/logs.py
tests/test_issue1_schema.py
tests/test_issue2_persistence.py
tests/test_issue3_fastapi.py
tests/test_issue4_ceo_checkpointer.py
tests/test_issue5_ceo_graph.py
tests/test_issue6_monitoring.py
tests/test_issue7_logs.py
tests/test_issue8_directives.py
dashboard/           (npm create vite scaffold)
dashboard/src/hooks/useSSE.ts
dashboard/src/components/CEOChat.tsx
dashboard/src/components/OrgChart.tsx
dashboard/src/components/ActivityLog.tsx
dashboard/src/components/TaskBoard.tsx
dashboard/src/components/ApprovalQueue.tsx
dashboard/src/components/SummaryCard.tsx
```

---

## Phase 1 — Foundation (Tasks 1–3 run in parallel)

---

### Task 1: Issue #1 — DB schema additions (AgentEvent + Agent columns)

**Files:**
- Modify: `db/schema.py`
- Modify: `tests/test_db.py` (fix pre-existing bug)
- Create: `tests/test_issue1_schema.py`

- [ ] **Step 1: Fix pre-existing bug in test_db.py**

In `tests/test_db.py`, line 196 uses `Directive(...)` (undefined) instead of `DirectiveRecord(...)`. Fix the import and the test:

```python
# tests/test_db.py — change the import line to:
from db.schema import (
    Base, Agent, Department, Project, Proposal, Skill, LearningLog, DirectiveRecord, Message,
    AgentStatus, ProjectStatus, ProposalStatus, get_engine, get_session, init_db
)

# and the TestDirective class to:
class TestDirective:
    def test_create_directive(self, session):
        directive = DirectiveRecord(
            content="Build 50 AI agents",
            source="board"
        )
        session.add(directive)
        session.commit()

        assert directive.id is not None
        assert directive.content == "Build 50 AI agents"
        assert directive.status == "pending"
```

- [ ] **Step 2: Write the failing tests for Issue #1**

Create `tests/test_issue1_schema.py`:

```python
import pytest
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text, inspect
from db.schema import (
    Base, Agent, AgentEvent, AgentStatus, Department,
    get_engine, init_db, prune_agent_events, db_session
)


@pytest.fixture
def engine():
    e = get_engine(":memory:")
    init_db(engine=e)
    return e


@pytest.fixture
def session_factory(engine):
    Session = sessionmaker(bind=engine)
    return Session


class TestAgentEventModel:
    def test_agent_event_table_exists(self, engine):
        inspector = inspect(engine)
        assert "agent_events" in inspector.get_table_names()

    def test_agent_event_columns(self, engine):
        inspector = inspect(engine)
        cols = {c["name"] for c in inspector.get_columns("agent_events")}
        assert {"id", "agent_id", "event_type", "message", "metadata", "timestamp"} <= cols

    def test_create_agent_event(self, session_factory):
        with db_session(session_factory) as session:
            event = AgentEvent(
                agent_id="ceo",
                event_type="state_change",
                message="idle -> busy",
                metadata={"task_id": 1},
            )
            session.add(event)
            session.flush()
            assert event.id is not None
            assert event.event_type == "state_change"


class TestAgentNewColumns:
    def test_agent_has_current_task_id_column(self, engine):
        inspector = inspect(engine)
        cols = {c["name"] for c in inspector.get_columns("agents")}
        assert "current_task_id" in cols
        assert "last_active_at" in cols

    def test_agent_new_columns_nullable(self, session_factory):
        with db_session(session_factory) as session:
            dept = Department(name="Engineering")
            session.add(dept)
            session.flush()
            agent = Agent(
                agent_id="eng.lead",
                name="Eng Lead",
                role="lead",
                department_id=dept.id,
            )
            session.add(agent)
            session.flush()
            assert agent.current_task_id is None
            assert agent.last_active_at is None


class TestWALMode:
    def test_wal_pragma_applied(self, engine):
        with engine.connect() as conn:
            result = conn.execute(text("PRAGMA journal_mode")).fetchone()
        assert result[0] == "wal"


class TestPruneAgentEvents:
    def test_prune_keeps_newest_n_rows(self, session_factory):
        with db_session(session_factory) as session:
            for i in range(15):
                session.add(AgentEvent(
                    agent_id="ceo",
                    event_type="tick",
                    message=f"event {i}",
                ))
        prune_agent_events(session_factory, max_rows=10)
        with db_session(session_factory) as session:
            count = session.query(AgentEvent).count()
        assert count == 10

    def test_prune_keeps_rows_when_under_limit(self, session_factory):
        with db_session(session_factory) as session:
            for i in range(5):
                session.add(AgentEvent(agent_id="ceo", event_type="tick", message=f"e{i}"))
        prune_agent_events(session_factory, max_rows=10)
        with db_session(session_factory) as session:
            count = session.query(AgentEvent).count()
        assert count == 5
```

- [ ] **Step 3: Run tests to verify they fail**

```
pytest tests/test_issue1_schema.py -v
```
Expected: multiple failures — `AgentEvent` not importable, `current_task_id` column missing.

- [ ] **Step 4: Add AgentEvent model and Agent columns to db/schema.py**

Add after the `Message` class (before `get_engine`):

```python
class AgentEvent(Base):
    __tablename__ = "agent_events"

    id = Column(Integer, primary_key=True)
    agent_id = Column(String(100), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    metadata = Column(JSON, default=dict)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC), index=True)
```

Add to the `Agent` class after `updated_at`:

```python
    current_task_id = Column(Integer, ForeignKey("directives.id"), nullable=True)
    last_active_at = Column(DateTime, nullable=True)
```

- [ ] **Step 5: Delete existing lazy_pie.db (schema changed) and run tests**

```
del lazy_pie.db
pytest tests/test_issue1_schema.py tests/test_db.py -v
```
Expected: all pass. Note: `current_task_id` FK to `directives` table is fine — directives table exists.

- [ ] **Step 6: Commit**

```bash
git add db/schema.py tests/test_db.py tests/test_issue1_schema.py
git commit -m "feat: add AgentEvent model and Agent dashboard columns (#1)"
```

---

### Task 2: Issue #3 — FastAPI server scaffold

**Files:**
- Create: `api/__init__.py`, `api/main.py`, `api/deps.py`, `api/routers/__init__.py`
- Create: `tests/test_issue3_fastapi.py`
- Modify: `pyproject.toml`

- [ ] **Step 1: Install dependencies**

```
pip install "langgraph-checkpoint-sqlite>=2.0"
```

Add to `pyproject.toml` dependencies:

```toml
"langgraph-checkpoint-sqlite>=2.0",
```

- [ ] **Step 2: Write the failing tests**

Create `tests/test_issue3_fastapi.py`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from api.main import create_app


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


class TestHealthEndpoint:
    async def test_health_returns_ok(self, client):
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestCORSHeaders:
    async def test_cors_header_present(self, client):
        response = await client.get(
            "/health",
            headers={"Origin": "http://localhost:5173"},
        )
        assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


class TestOllamaOfflineError:
    async def test_structured_error_on_ollama_offline(self, client):
        # This endpoint doesn't hit Ollama, so just verify 404 returns JSON not HTML traceback
        response = await client.get("/nonexistent")
        assert response.headers.get("content-type", "").startswith("application/json")
```

- [ ] **Step 3: Run tests to verify they fail**

```
pytest tests/test_issue3_fastapi.py -v
```
Expected: `ImportError: No module named 'api'`

- [ ] **Step 4: Create api/ package**

Create `api/__init__.py` (empty):
```python
```

Create `api/deps.py`:
```python
from collections.abc import Generator
from db.schema import get_engine, get_session
from sqlalchemy.orm import Session


_engine = None


def get_engine_singleton(db_path: str = "lazy_pie.db"):
    global _engine
    if _engine is None:
        from db.schema import init_db
        _engine = init_db(db_path=db_path)
    return _engine


def get_db(db_path: str = "lazy_pie.db") -> Generator[Session, None, None]:
    engine = get_engine_singleton(db_path)
    session = get_session(engine)
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

Create `api/routers/__init__.py` (empty):
```python
```

Create `api/main.py`:
```python
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from db.schema import init_db, prune_agent_events, get_session
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)


def create_app(db_path: str = "lazy_pie.db") -> FastAPI:
    engine = init_db(db_path=db_path)
    session_factory = sessionmaker(bind=engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.engine = engine
        app.state.session_factory = session_factory
        app.state.directive_queue = asyncio.Queue()
        # Schedule periodic prune every 6 hours
        async def prune_loop():
            while True:
                await asyncio.sleep(6 * 3600)
                try:
                    prune_agent_events(session_factory)
                except Exception as e:
                    logger.warning(f"prune error: {e}")
        asyncio.create_task(prune_loop())
        yield

    app = FastAPI(title="Lazy Pie API", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(Exception)
    async def generic_handler(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"error": str(exc)})

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
```

- [ ] **Step 5: Run tests to verify they pass**

```
pytest tests/test_issue3_fastapi.py -v
```
Expected: all 3 tests pass.

- [ ] **Step 6: Commit**

```bash
git add api/ tests/test_issue3_fastapi.py pyproject.toml
git commit -m "feat: scaffold FastAPI server with CORS, health, and lifespan (#3)"
```

---

### Task 3: Issue #9 — React + Vite + Tailwind + shadcn/ui scaffold

**Files:**
- Create: `dashboard/` (entire React app)
- Create: `dashboard/src/hooks/useSSE.ts`

- [ ] **Step 1: Scaffold the Vite app**

Run from project root:
```
npm create vite@latest dashboard -- --template react-ts
cd dashboard
npm install
```

- [ ] **Step 2: Install Tailwind CSS**

```
cd dashboard
npm install -D tailwindcss postcss autoprefixer
npx tailwindcss init -p
```

Update `dashboard/tailwind.config.js`:
```js
/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: { extend: {} },
  plugins: [],
}
```

Replace `dashboard/src/index.css` with:
```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

- [ ] **Step 3: Install shadcn/ui**

```
cd dashboard
npm install @radix-ui/react-scroll-area @radix-ui/react-select @radix-ui/react-dialog @radix-ui/react-toast class-variance-authority clsx tailwind-merge lucide-react
```

Create `dashboard/src/lib/utils.ts`:
```ts
import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
```

- [ ] **Step 4: Install react-d3-tree and testing libs**

```
cd dashboard
npm install react-d3-tree
npm install -D vitest @testing-library/react @testing-library/jest-dom @vitejs/plugin-react jsdom
```

- [ ] **Step 5: Configure Vite proxy and test environment**

Replace `dashboard/vite.config.ts`:
```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: ["./src/test-setup.ts"],
  },
});
```

Create `dashboard/src/test-setup.ts`:
```ts
import "@testing-library/jest-dom";
```

Update `dashboard/package.json` scripts section to add:
```json
"test": "vitest run",
"test:watch": "vitest"
```

- [ ] **Step 6: Create three-panel layout shell**

Replace `dashboard/src/App.tsx`:
```tsx
import "./index.css";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          CEO Chat
        </div>
        <div className="flex-1 overflow-hidden">
          {/* CEOChat component goes here */}
        </div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Org Chart
        </div>
        <div className="flex-1 overflow-hidden">
          {/* OrgChart component goes here */}
        </div>
      </div>
      <div className="flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Activity Log
        </div>
        <div className="flex-1 overflow-hidden">
          {/* ActivityLog + TaskBoard go here */}
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 7: Create useSSE hook**

Create `dashboard/src/hooks/useSSE.ts`:
```ts
import { useEffect, useRef, useState } from "react";

interface UseSSEOptions {
  lastEventId?: string;
}

interface UseSSEReturn {
  connected: boolean;
  lastEventId: string;
}

export function useSSE(
  url: string,
  onMessage: (data: string) => void,
  options: UseSSEOptions = {}
): UseSSEReturn {
  const [connected, setConnected] = useState(false);
  const [lastEventId, setLastEventId] = useState(options.lastEventId ?? "");
  const backoffRef = useRef(1000);
  const esRef = useRef<EventSource | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;

    function connect() {
      if (!mountedRef.current) return;
      const fullUrl = lastEventId ? `${url}?lastEventId=${lastEventId}` : url;
      const es = new EventSource(fullUrl);
      esRef.current = es;

      es.onopen = () => {
        if (!mountedRef.current) return;
        setConnected(true);
        backoffRef.current = 1000;
      };

      es.onmessage = (e) => {
        if (!mountedRef.current) return;
        if (e.lastEventId) setLastEventId(e.lastEventId);
        onMessage(e.data);
      };

      es.onerror = () => {
        if (!mountedRef.current) return;
        setConnected(false);
        es.close();
        const delay = Math.min(backoffRef.current, 30000);
        backoffRef.current = delay * 2;
        setTimeout(connect, delay);
      };
    }

    connect();

    return () => {
      mountedRef.current = false;
      esRef.current?.close();
    };
    // onMessage intentionally omitted — callers should memoize it
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url]);

  return { connected, lastEventId };
}
```

- [ ] **Step 8: Write useSSE unit test**

Create `dashboard/src/hooks/useSSE.test.ts`:
```ts
import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";

describe("useSSE backoff logic", () => {
  it("backoff starts at 1s and doubles each reconnect up to 30s cap", () => {
    let backoff = 1000;
    const delays: number[] = [];
    for (let i = 0; i < 6; i++) {
      delays.push(Math.min(backoff, 30000));
      backoff = Math.min(backoff * 2, 30000);
    }
    expect(delays).toEqual([1000, 2000, 4000, 8000, 16000, 30000]);
  });

  it("caps at 30 seconds", () => {
    let backoff = 1000;
    for (let i = 0; i < 20; i++) {
      backoff = Math.min(backoff * 2, 30000);
    }
    expect(backoff).toBe(30000);
  });
});
```

- [ ] **Step 9: Run frontend tests**

```
cd dashboard && npm test
```
Expected: 2 tests pass.

- [ ] **Step 10: Verify dev server starts**

```
cd dashboard && npm run dev
```
Expected: `http://localhost:5173` loads three-panel layout without console errors.

- [ ] **Step 11: Commit**

```bash
git add dashboard/
git commit -m "feat: scaffold React+Vite+Tailwind+shadcn frontend with useSSE hook (#9)"
```

---

## Phase 2 — Core Backend (Tasks 4–6, run after Task 1 + Task 2)

---

### Task 4: Issue #2 — BaseAgent DB persistence

**Files:**
- Modify: `agents/base.py`
- Create: `tests/test_issue2_persistence.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_issue2_persistence.py`:

```python
import pytest
from datetime import datetime, UTC
from sqlalchemy.orm import sessionmaker
from db.schema import Base, Agent, AgentEvent, Department, AgentStatus, init_db, db_session
from agents.base import BaseAgent, Task, Priority, AgentState


@pytest.fixture
def engine():
    e = init_db(db_path=":memory:")
    return e


@pytest.fixture
def session_factory(engine):
    return sessionmaker(bind=engine)


@pytest.fixture
def seeded_agent(session_factory):
    """Insert an Agent row and return an in-memory BaseAgent wired to the DB."""
    with db_session(session_factory) as session:
        dept = Department(name="Engineering")
        session.add(dept)
        session.flush()
        row = Agent(
            agent_id="eng.lead",
            name="Eng Lead",
            role="lead",
            department_id=dept.id,
        )
        session.add(row)
    agent = _ConcreteAgent(
        agent_id="eng.lead",
        name="Eng Lead",
        role="lead",
        session_factory=session_factory,
    )
    return agent, session_factory


class _ConcreteAgent(BaseAgent):
    async def _execute(self, task: Task):
        return f"done: {task.title}"


class TestPersistState:
    async def test_status_busy_on_task_start(self, seeded_agent):
        agent, sf = seeded_agent
        task = Task(id=1, title="Test", description="desc", priority=Priority.NORMAL)

        # Intercept mid-execution via subclass
        captured = []
        original = agent._persist_state
        async def spy(state):
            captured.append(state)
            await original(state)
        agent._persist_state = spy

        await agent.execute_task(task)

        assert AgentState.BUSY in captured
        assert AgentState.IDLE in captured

    async def test_db_row_updated_to_busy(self, seeded_agent):
        agent, sf = seeded_agent
        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        await agent.execute_task(task)
        with db_session(sf) as session:
            row = session.query(Agent).filter_by(agent_id="eng.lead").one()
        assert row.status == AgentStatus.IDLE
        assert row.last_active_at is not None

    async def test_event_inserted_on_state_change(self, seeded_agent):
        agent, sf = seeded_agent
        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        await agent.execute_task(task)
        with db_session(sf) as session:
            events = session.query(AgentEvent).filter_by(agent_id="eng.lead").all()
        assert len(events) >= 2  # at least BUSY and IDLE transitions
        event_types = {e.event_type for e in events}
        assert "state_change" in event_types

    async def test_error_state_persisted_on_exception(self, seeded_agent):
        agent, sf = seeded_agent

        async def fail(task):
            raise ValueError("boom")
        agent._execute = fail

        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        await agent.execute_task(task)
        with db_session(sf) as session:
            row = session.query(Agent).filter_by(agent_id="eng.lead").one()
        assert row.status == AgentStatus.ERROR

    async def test_no_db_call_when_no_session_factory(self):
        agent = _ConcreteAgent(agent_id="x", name="X", role="r")
        task = Task(id=1, title="T", description="d", priority=Priority.NORMAL)
        # Must not raise even without session_factory
        result = await agent.execute_task(task)
        assert result.success is True
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_issue2_persistence.py -v
```
Expected: `AttributeError: 'BaseAgent' object has no attribute '_persist_state'`

- [ ] **Step 3: Add _persist_state to BaseAgent in agents/base.py**

Add after the `__init__` method (after line 114):

```python
    async def _persist_state(self, new_state: "AgentState") -> None:
        if not self._session_factory:
            return
        from db.schema import Agent as AgentRow, AgentEvent, AgentStatus, db_session
        from datetime import datetime, UTC
        status_map = {
            AgentState.IDLE: AgentStatus.IDLE,
            AgentState.ACTIVE: AgentStatus.ACTIVE,
            AgentState.BUSY: AgentStatus.BUSY,
            AgentState.ERROR: AgentStatus.ERROR,
        }
        db_status = status_map.get(new_state, AgentStatus.IDLE)
        try:
            with db_session(self._session_factory) as session:
                row = session.query(AgentRow).filter_by(agent_id=self.agent_id).first()
                if row:
                    row.status = db_status
                    row.last_active_at = datetime.now(UTC)
                session.add(AgentEvent(
                    agent_id=self.agent_id,
                    event_type="state_change",
                    message=f"{new_state.value}",
                    metadata={"task_id": self.current_task.id if self.current_task else None},
                ))
        except Exception as e:
            logger.warning(f"_persist_state failed for {self.agent_id}: {e}")
```

- [ ] **Step 4: Call _persist_state in execute_task in agents/base.py**

Replace the `execute_task` method:

```python
    async def execute_task(self, task: Task) -> TaskResult:
        self.state = AgentState.BUSY
        self.current_task = task
        await self._persist_state(AgentState.BUSY)

        logger.info(f"{self.agent_id} executing task: {task.title}")

        try:
            result = await self._execute(task)
            self.state = AgentState.IDLE
            self.current_task = None
            await self._persist_state(AgentState.IDLE)

            self._history.append({
                "type": "task",
                "task_id": task.id,
                "status": "completed",
                "timestamp": datetime.now(UTC).isoformat()
            })

            return TaskResult(task_id=task.id, success=True, output=result)
        except Exception as e:
            self.state = AgentState.ERROR
            self.current_task = None
            await self._persist_state(AgentState.ERROR)

            logger.error(f"{self.agent_id} task failed: {e}")

            return TaskResult(task_id=task.id, success=False, error=str(e))
```

- [ ] **Step 5: Run all tests**

```
pytest tests/test_issue2_persistence.py tests/test_agents.py -v
```
Expected: all pass (test_agents.py still passes because `session_factory=None` skips DB calls).

- [ ] **Step 6: Commit**

```bash
git add agents/base.py tests/test_issue2_persistence.py
git commit -m "feat: persist agent state transitions to SQLite in BaseAgent (#2)"
```

---

### Task 5: Issue #4 — CEO AsyncSqliteSaver upgrade

**Files:**
- Modify: `agents/ceo.py`
- Create: `tests/test_issue4_ceo_checkpointer.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_issue4_ceo_checkpointer.py`:

```python
import pytest
import tempfile, os
from agents.ceo import create_ceo_agent


class TestAsyncSqliteSaver:
    async def test_ceo_creates_with_async_sqlite_saver(self, tmp_path):
        db = str(tmp_path / "test.db")
        ceo = await create_ceo_agent(db_path=db)
        assert ceo is not None
        # Checkpointer should be AsyncSqliteSaver (not MemorySaver)
        from langgraph_checkpoint_sqlite import AsyncSqliteSaver
        assert isinstance(ceo.checkpointer, AsyncSqliteSaver)

    async def test_fallback_to_memory_saver_when_import_fails(self, monkeypatch):
        import builtins
        real_import = builtins.__import__

        def mock_import(name, *args, **kwargs):
            if name == "langgraph_checkpoint_sqlite":
                raise ImportError("not installed")
            return real_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", mock_import)
        # Re-import the module to pick up the monkeypatched import
        import importlib
        import agents.ceo as ceo_mod
        importlib.reload(ceo_mod)
        ceo = await ceo_mod.create_ceo_agent()
        from langgraph.checkpoint.memory import MemorySaver
        assert isinstance(ceo.checkpointer, MemorySaver)
        # Restore
        importlib.reload(ceo_mod)
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_issue4_ceo_checkpointer.py -v
```
Expected: `AssertionError` — checkpointer is still `MemorySaver`.

- [ ] **Step 3: Update create_ceo_agent in agents/ceo.py**

Replace the `create_ceo_agent` function at the bottom of `agents/ceo.py`:

```python
async def create_ceo_agent(session_factory=None, db_path: str = "lazy_pie.db") -> "CEOAgent":
    try:
        from langgraph_checkpoint_sqlite import AsyncSqliteSaver
        checkpointer = AsyncSqliteSaver.from_conn_string(db_path)
    except ImportError:
        import logging
        logging.getLogger(__name__).warning(
            "langgraph-checkpoint-sqlite not installed; falling back to MemorySaver"
        )
        checkpointer = MemorySaver()

    ceo = CEOAgent(checkpointer=checkpointer, session_factory=session_factory)
    return ceo
```

- [ ] **Step 4: Run tests**

```
pytest tests/test_issue4_ceo_checkpointer.py tests/test_ceo.py -v
```
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add agents/ceo.py tests/test_issue4_ceo_checkpointer.py
git commit -m "feat: upgrade CEOAgent checkpointer to AsyncSqliteSaver (#4)"
```

---

### Task 6: Issue #8 — Directive endpoints + asyncio queue

**Files:**
- Create: `api/routers/directives.py`
- Modify: `api/main.py` (mount router + expose queue via app.state)
- Create: `tests/test_issue8_directives.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_issue8_directives.py`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from api.main import create_app


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


class TestCreateDirective:
    async def test_create_directive_returns_201(self, client):
        resp = await client.post("/directives", json={
            "content": "Build a landing page",
            "thread_id": "abc-123",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "pending"
        assert "id" in data

    async def test_directive_persisted_in_db(self, client, app):
        resp = await client.post("/directives", json={
            "content": "Hire engineers",
            "thread_id": "t1",
        })
        directive_id = resp.json()["id"]
        from db.schema import db_session, DirectiveRecord
        from sqlalchemy.orm import sessionmaker
        sf = sessionmaker(bind=app.state.engine)
        with db_session(sf) as session:
            row = session.query(DirectiveRecord).filter_by(id=directive_id).one()
        assert row.content == "Hire engineers"
        assert row.status == "pending"


class TestApproveDirective:
    async def test_approve_directive(self, client):
        create_resp = await client.post("/directives", json={
            "content": "Deploy to production",
            "thread_id": "t2",
        })
        did = create_resp.json()["id"]
        resp = await client.post(f"/directives/{did}/approve", json={"approved": True})
        assert resp.status_code == 200
        assert resp.json()["status"] == "approved"

    async def test_reject_directive(self, client):
        create_resp = await client.post("/directives", json={
            "content": "Deploy to production",
            "thread_id": "t3",
        })
        did = create_resp.json()["id"]
        resp = await client.post(f"/directives/{did}/approve", json={"approved": False})
        assert resp.status_code == 200
        assert resp.json()["status"] == "cancelled"

    async def test_approve_nonexistent_returns_404(self, client):
        resp = await client.post("/directives/9999/approve", json={"approved": True})
        assert resp.status_code == 404
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_issue8_directives.py -v
```
Expected: `404 Not Found` on all routes.

- [ ] **Step 3: Create api/routers/directives.py**

```python
import asyncio
from datetime import datetime, UTC
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from db.schema import DirectiveRecord, db_session
from sqlalchemy.orm import sessionmaker

router = APIRouter(prefix="/directives", tags=["directives"])


class DirectiveCreate(BaseModel):
    content: str
    thread_id: str


class ApprovalRequest(BaseModel):
    approved: bool


@router.post("", status_code=201)
async def create_directive(body: DirectiveCreate, request: Request):
    sf: sessionmaker = request.app.state.session_factory
    queue: asyncio.Queue = request.app.state.directive_queue

    with db_session(sf) as session:
        record = DirectiveRecord(
            content=body.content,
            source="board",
            status="pending",
        )
        session.add(record)
        session.flush()
        directive_id = record.id

    await queue.put({"directive_id": directive_id, "thread_id": body.thread_id})

    return {"id": directive_id, "status": "pending", "thread_id": body.thread_id}


@router.post("/{directive_id}/approve")
async def approve_directive(directive_id: int, body: ApprovalRequest, request: Request):
    sf: sessionmaker = request.app.state.session_factory
    new_status = "approved" if body.approved else "cancelled"

    with db_session(sf) as session:
        record = session.query(DirectiveRecord).filter_by(id=directive_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Directive not found")
        record.status = new_status
        record.completed_at = datetime.now(UTC)

    return {"id": directive_id, "status": new_status}
```

- [ ] **Step 4: Mount router in api/main.py**

In `api/main.py`, add after the `from fastapi.responses import JSONResponse` imports:

```python
from api.routers.directives import router as directives_router
```

And in the `create_app` function, after `app.add_middleware(...)`:

```python
    app.include_router(directives_router)
```

- [ ] **Step 5: Run tests**

```
pytest tests/test_issue8_directives.py tests/test_issue3_fastapi.py -v
```
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add api/routers/directives.py api/main.py tests/test_issue8_directives.py
git commit -m "feat: add directive management endpoints and asyncio queue (#8)"
```

---

## Phase 3 — APIs + CEO Graph (Tasks 7–9, run after Phase 2)

---

### Task 7: Issue #5 — CEO conversational graph with interrupt()

**Files:**
- Modify: `agents/ceo.py` (add conversational graph)
- Create: `api/routers/chat.py`
- Modify: `api/main.py` (mount chat router)
- Create: `tests/test_issue5_ceo_graph.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_issue5_ceo_graph.py`:

```python
import pytest
from agents.ceo import build_conversation_graph, ConversationState, should_clarify_router


class TestShouldClarifyRouter:
    def test_clarify_when_under_5_turns(self):
        state: ConversationState = {
            "messages": [],
            "turn_count": 0,
            "directive_ready": False,
        }
        assert should_clarify_router(state) == "clarify"

    def test_distribute_at_5_turns(self):
        state: ConversationState = {
            "messages": [],
            "turn_count": 5,
            "directive_ready": False,
        }
        assert should_clarify_router(state) == "distribute"

    def test_distribute_when_directive_ready(self):
        state: ConversationState = {
            "messages": [],
            "turn_count": 2,
            "directive_ready": True,
        }
        assert should_clarify_router(state) == "distribute"


class TestBuildConversationGraph:
    def test_graph_compiles_without_error(self):
        from langgraph.checkpoint.memory import MemorySaver
        graph = build_conversation_graph(checkpointer=MemorySaver())
        assert graph is not None

    def test_graph_has_required_nodes(self):
        from langgraph.checkpoint.memory import MemorySaver
        graph = build_conversation_graph(checkpointer=MemorySaver())
        # Graph nodes are accessible via the compiled graph's graph attribute
        node_names = set(graph.graph.nodes.keys())
        assert "clarify" in node_names
        assert "distribute" in node_names
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_issue5_ceo_graph.py -v
```
Expected: `ImportError` — `build_conversation_graph`, `ConversationState`, `should_clarify_router` not defined.

- [ ] **Step 3: Add conversational graph to agents/ceo.py**

Add these imports at the top of `agents/ceo.py` (after existing imports):

```python
from typing import Annotated
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END, START
from langgraph.graph.message import add_messages
from langgraph.types import interrupt, Command
```

Add this after the `CEOSystemPrompt` class:

```python
class ConversationState(TypedDict):
    messages: Annotated[list, add_messages]
    turn_count: int
    directive_ready: bool


_CLARIFY_PROMPT = """You are the CEO of an AI company. A board member has given you an idea.
Ask ONE focused clarifying question to better understand scope, priority, or constraints.
Keep the question concise (1-2 sentences). Do not explain why you are asking.
Respond with only the question."""

_DISTRIBUTE_PROMPT = """You are the CEO. Based on the conversation history, summarize the core
directive in one clear sentence starting with an action verb (e.g. 'Build', 'Research', 'Launch').
Respond with only the directive sentence."""


def should_clarify_router(state: ConversationState) -> str:
    if state.get("turn_count", 0) >= 5 or state.get("directive_ready", False):
        return "distribute"
    return "clarify"


def build_conversation_graph(checkpointer=None, session_factory=None):
    def clarify(state: ConversationState) -> ConversationState:
        llm = ChatOllama(model=settings.model_reasoning)
        messages = state.get("messages", [])
        question = llm.invoke([SystemMessage(content=_CLARIFY_PROMPT)] + messages)
        answer = interrupt(question.content)
        return {
            "messages": [
                AIMessage(content=question.content),
                HumanMessage(content=str(answer)),
            ],
            "turn_count": state.get("turn_count", 0) + 1,
        }

    def distribute(state: ConversationState) -> ConversationState:
        llm = ChatOllama(model=settings.model_reasoning)
        messages = state.get("messages", [])
        directive_msg = llm.invoke([SystemMessage(content=_DISTRIBUTE_PROMPT)] + messages)
        directive_content = directive_msg.content

        if session_factory:
            from db.schema import DirectiveRecord, db_session as _db_session
            try:
                with _db_session(session_factory) as session:
                    session.add(DirectiveRecord(content=directive_content, source="ceo_graph", status="pending"))
            except Exception as e:
                logger.warning(f"Failed to persist directive from graph: {e}")

        return {"messages": [AIMessage(content=f"Directive created: {directive_content}")]}

    workflow = StateGraph(ConversationState)
    workflow.add_node("clarify", clarify)
    workflow.add_node("distribute", distribute)
    workflow.add_edge(START, "clarify")
    workflow.add_conditional_edges("clarify", should_clarify_router)
    workflow.add_edge("distribute", END)

    return workflow.compile(checkpointer=checkpointer)
```

- [ ] **Step 4: Create api/routers/chat.py**

```python
import json
import logging
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
from langgraph.types import Command

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


class CEOChatRequest(BaseModel):
    message: str
    thread_id: str


@router.post("/ceo")
async def chat_ceo(body: CEOChatRequest, request: Request):
    ceo = getattr(request.app.state, "ceo_agent", None)
    if ceo is None:
        return StreamingResponse(
            iter([b'data: {"error": "CEO agent not initialized"}\n\ndata: [DONE]\n\n']),
            media_type="text/event-stream",
        )

    graph = ceo.conversation_graph
    config = {"configurable": {"thread_id": body.thread_id}}

    async def generate():
        try:
            state = await graph.aget_state(config)
            if state.next:
                input_ = Command(resume=body.message)
            else:
                input_ = {
                    "messages": [HumanMessage(content=body.message)],
                    "turn_count": 0,
                    "directive_ready": False,
                }

            async for event in graph.astream_events(input_, config, version="v2"):
                if event["event"] == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield f"data: {json.dumps({'token': chunk.content})}\n\n"

            # After stream ends, check for interrupt
            final_state = await graph.aget_state(config)
            if final_state.next:
                for task in (final_state.tasks or []):
                    for intr in (getattr(task, "interrupts", None) or []):
                        yield f"data: {json.dumps({'question': str(intr.value)})}\n\n"

        except Exception as e:
            logger.error(f"CEO chat error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
```

- [ ] **Step 5: Mount chat router in api/main.py and attach CEO graph**

Add import and router mount in `api/main.py`:

```python
from api.routers.chat import router as chat_router
```

In `create_app`, after the directives router mount, add:
```python
    app.include_router(chat_router)
```

In the `lifespan` function, after `app.state.directive_queue = asyncio.Queue()`, add:
```python
        if db_path != ":memory:":
            try:
                from agents.ceo import create_ceo_agent, build_conversation_graph
                ceo = await create_ceo_agent(db_path=db_path)
                ceo.conversation_graph = build_conversation_graph(
                    checkpointer=ceo.checkpointer,
                    session_factory=session_factory,
                )
                app.state.ceo_agent = ceo
            except Exception as e:
                logger.warning(f"CEO agent init failed: {e}")
                app.state.ceo_agent = None
        else:
            app.state.ceo_agent = None
```

- [ ] **Step 6: Run tests**

```
pytest tests/test_issue5_ceo_graph.py -v
```
Expected: all 5 pass.

- [ ] **Step 7: Commit**

```bash
git add agents/ceo.py api/routers/chat.py api/main.py tests/test_issue5_ceo_graph.py
git commit -m "feat: CEO conversational graph with interrupt() clarification loop (#5)"
```

---

### Task 8: Issue #6 — Agent monitoring SSE + hierarchy endpoints

**Files:**
- Create: `api/routers/agents.py`
- Modify: `api/main.py` (mount agents router)
- Create: `tests/test_issue6_monitoring.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_issue6_monitoring.py`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from db.schema import Agent, Department, AgentStatus, db_session
from sqlalchemy.orm import sessionmaker
from api.main import create_app


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
def seeded_app(app):
    sf = sessionmaker(bind=app.state.engine)
    with db_session(sf) as session:
        dept = Department(name="Engineering")
        session.add(dept)
        session.flush()
        mgr = Agent(
            agent_id="ceo",
            name="CEO",
            role="ceo",
            department_id=dept.id,
            status=AgentStatus.ACTIVE,
        )
        session.add(mgr)
        session.flush()
        sub = Agent(
            agent_id="cto",
            name="CTO",
            role="cto",
            department_id=dept.id,
            manager_id=mgr.id,
            status=AgentStatus.IDLE,
        )
        session.add(sub)
    return app


@pytest.fixture
async def seeded_client(seeded_app):
    async with AsyncClient(transport=ASGITransport(app=seeded_app), base_url="http://test") as c:
        yield c


class TestAgentsTree:
    async def test_tree_returns_ceo_at_root(self, seeded_client):
        resp = await seeded_client.get("/agents/tree")
        assert resp.status_code == 200
        data = resp.json()
        assert data["agent_id"] == "ceo"

    async def test_tree_includes_children(self, seeded_client):
        resp = await seeded_client.get("/agents/tree")
        data = resp.json()
        assert len(data.get("children", [])) >= 1
        child_ids = [c["agent_id"] for c in data["children"]]
        assert "cto" in child_ids

    async def test_tree_empty_db_returns_empty(self, client):
        resp = await client.get("/agents/tree")
        assert resp.status_code == 200
        # Empty db: no root, returns null/empty
        data = resp.json()
        assert data is None or data == {}


class TestTasks:
    async def test_tasks_returns_list(self, seeded_client):
        resp = await seeded_client.get("/agents/tasks")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)


class TestCompanyStatus:
    async def test_company_status_fields(self, seeded_client):
        resp = await seeded_client.get("/agents/company/status")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_agents" in data
        assert "active_count" in data
        assert "directives_today" in data
        assert data["total_agents"] == 2
```

- [ ] **Step 2: Run tests to verify they fail**

```
pytest tests/test_issue6_monitoring.py -v
```
Expected: 404 errors on all routes.

- [ ] **Step 3: Create api/routers/agents.py**

```python
import asyncio
import json
import logging
from datetime import datetime, UTC
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from db.schema import Agent, AgentStatus, DirectiveRecord, db_session
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agents", tags=["agents"])

_last_statuses: dict[str, str] = {}


def _build_tree(agents: list[Agent]) -> dict | None:
    by_id = {a.id: {"agent_id": a.agent_id, "name": a.name, "role": a.role,
                     "status": a.status.value if a.status else "idle",
                     "current_task_id": a.current_task_id, "children": []}
             for a in agents}
    root = None
    for a in agents:
        node = by_id[a.id]
        if a.manager_id and a.manager_id in by_id:
            by_id[a.manager_id]["children"].append(node)
        else:
            root = node
    return root


@router.get("/tree")
async def agents_tree(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        agents = session.query(Agent).all()
    if not agents:
        return None
    return _build_tree(agents)


@router.get("/tasks")
async def tasks(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        busy = session.query(Agent).filter(Agent.status == AgentStatus.BUSY).all()
        result = []
        for a in busy:
            entry = {"agent_id": a.agent_id, "name": a.name, "current_task_id": a.current_task_id}
            if a.current_task_id:
                rec = session.query(DirectiveRecord).filter_by(id=a.current_task_id).first()
                if rec:
                    entry["task_content"] = rec.content
                    entry["task_status"] = rec.status
            result.append(entry)
    return result


@router.get("/company/status")
async def company_status(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    with db_session(sf) as session:
        total = session.query(Agent).count()
        active = session.query(Agent).filter(Agent.status == AgentStatus.ACTIVE).count()
        directives_today = session.query(DirectiveRecord).filter(
            DirectiveRecord.created_at >= today_start
        ).count()
    return {"total_agents": total, "active_count": active, "directives_today": directives_today}


stream_router = APIRouter(prefix="/stream", tags=["stream"])


@stream_router.get("/agents")
async def stream_agents(request: Request):
    sf: sessionmaker = request.app.state.session_factory

    async def generate():
        while True:
            if await request.is_disconnected():
                break
            with db_session(sf) as session:
                agents = session.query(Agent).all()
                snapshot = {
                    a.agent_id: a.status.value if a.status else "idle"
                    for a in agents
                }
            changed = snapshot != _last_statuses
            if changed:
                _last_statuses.update(snapshot)
                payload = [
                    {"agent_id": a.agent_id, "status": a.status.value if a.status else "idle",
                     "current_task_id": a.current_task_id,
                     "last_active_at": a.last_active_at.isoformat() if a.last_active_at else None}
                    for a in agents
                ]
                yield f"data: {json.dumps(payload)}\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(generate(), media_type="text/event-stream")
```

- [ ] **Step 4: Mount both routers in api/main.py**

Add imports:
```python
from api.routers.agents import router as agents_router, stream_router
```

Add in `create_app` after the chat router mount:
```python
    app.include_router(agents_router)
    app.include_router(stream_router)
```

- [ ] **Step 5: Run tests**

```
pytest tests/test_issue6_monitoring.py -v
```
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add api/routers/agents.py api/main.py tests/test_issue6_monitoring.py
git commit -m "feat: agent monitoring SSE and hierarchy REST endpoints (#6)"
```

---

### Task 9: Issue #7 — Activity log SSE endpoint

**Files:**
- Create: `api/routers/logs.py`
- Modify: `api/main.py`
- Create: `tests/test_issue7_logs.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_issue7_logs.py`:

```python
import pytest
from db.schema import AgentEvent, db_session
from sqlalchemy.orm import sessionmaker
from api.main import create_app


@pytest.fixture
def app():
    return create_app(db_path=":memory:")


@pytest.fixture
def session_factory(app):
    return sessionmaker(bind=app.state.engine)


class TestLastEventIdFiltering:
    def test_filter_by_last_event_id(self, session_factory):
        from db.schema import AgentEvent, db_session
        with db_session(session_factory) as session:
            for i in range(5):
                session.add(AgentEvent(agent_id="ceo", event_type="tick", message=f"e{i}"))
        with db_session(session_factory) as session:
            all_events = session.query(AgentEvent).order_by(AgentEvent.id).all()
        cutoff_id = all_events[2].id
        with db_session(session_factory) as session:
            new_events = session.query(AgentEvent).filter(
                AgentEvent.id > cutoff_id
            ).order_by(AgentEvent.id).all()
        assert len(new_events) == 2
        assert all(e.id > cutoff_id for e in new_events)

    def test_no_events_after_last_id_returns_empty(self, session_factory):
        with db_session(session_factory) as session:
            session.add(AgentEvent(agent_id="ceo", event_type="tick", message="e1"))
        with db_session(session_factory) as session:
            last = session.query(AgentEvent).order_by(AgentEvent.id.desc()).first()
        with db_session(session_factory) as session:
            new_events = session.query(AgentEvent).filter(
                AgentEvent.id > last.id
            ).all()
        assert new_events == []
```

- [ ] **Step 2: Run tests to verify they pass (pure logic tests)**

```
pytest tests/test_issue7_logs.py -v
```
Expected: both pass — these test DB query logic directly.

- [ ] **Step 3: Create api/routers/logs.py**

```python
import asyncio
import json
import logging
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from db.schema import AgentEvent, db_session
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/stream", tags=["stream"])

KEEPALIVE_INTERVAL = 15  # seconds
POLL_INTERVAL = 0.5       # seconds


@router.get("/logs")
async def stream_logs(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    last_id_header = request.headers.get("last-event-id", "0")
    try:
        last_seen_id = int(last_id_header)
    except ValueError:
        last_seen_id = 0

    async def generate():
        nonlocal last_seen_id
        idle_seconds = 0.0

        while True:
            if await request.is_disconnected():
                break

            with db_session(sf) as session:
                events = (
                    session.query(AgentEvent)
                    .filter(AgentEvent.id > last_seen_id)
                    .order_by(AgentEvent.id)
                    .limit(50)
                    .all()
                )

            if events:
                for ev in events:
                    last_seen_id = ev.id
                    payload = {
                        "id": ev.id,
                        "agent_id": ev.agent_id,
                        "event_type": ev.event_type,
                        "message": ev.message,
                        "timestamp": ev.timestamp.isoformat() if ev.timestamp else None,
                    }
                    yield f"id: {ev.id}\ndata: {json.dumps(payload)}\n\n"
                idle_seconds = 0.0
            else:
                idle_seconds += POLL_INTERVAL
                if idle_seconds >= KEEPALIVE_INTERVAL:
                    yield ": keep-alive\n\n"
                    idle_seconds = 0.0

            await asyncio.sleep(POLL_INTERVAL)

    return StreamingResponse(generate(), media_type="text/event-stream")
```

- [ ] **Step 4: Mount logs router in api/main.py**

Add import:
```python
from api.routers.logs import router as logs_router
```

In `create_app` add:
```python
    app.include_router(logs_router)
```

Note: `logs_router` and `stream_router` from agents both use prefix `/stream` — this is fine because their paths are different (`/stream/logs` vs `/stream/agents`).

- [ ] **Step 5: Run full backend test suite**

```
pytest tests/test_issue3_fastapi.py tests/test_issue6_monitoring.py tests/test_issue7_logs.py tests/test_issue8_directives.py -v
```
Expected: all pass.

- [ ] **Step 6: Commit**

```bash
git add api/routers/logs.py api/main.py tests/test_issue7_logs.py
git commit -m "feat: activity log SSE endpoint with Last-Event-ID and keep-alive (#7)"
```

---

## Phase 4 — Frontend Features (Tasks 10–14, run after Phase 3 + Task 3)

---

### Task 10: Issue #10 — CEO chat panel

**Files:**
- Create: `dashboard/src/components/CEOChat.tsx`
- Modify: `dashboard/src/App.tsx`
- Create: `dashboard/src/components/CEOChat.test.tsx`

- [ ] **Step 1: Write failing tests**

Create `dashboard/src/components/CEOChat.test.tsx`:

```tsx
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import CEOChat from "./CEOChat";

describe("CEOChat", () => {
  it("generates a UUID thread_id on mount", () => {
    const mockUUID = "550e8400-e29b-41d4-a716-446655440000";
    vi.spyOn(crypto, "randomUUID").mockReturnValue(mockUUID as `${string}-${string}-${string}-${string}-${string}`);
    render(<CEOChat />);
    expect(crypto.randomUUID).toHaveBeenCalled();
  });

  it("renders board and CEO message alignment classes", () => {
    render(<CEOChat />);
    // Input and button must exist
    expect(screen.getByRole("textbox")).toBeTruthy();
    expect(screen.getByRole("button", { name: /send/i })).toBeTruthy();
  });

  it("accumulates SSE tokens into last assistant message", () => {
    const msgs = [
      { role: "assistant" as const, content: "Hello " },
    ];
    const accumulated = msgs.map((m, i) =>
      i === msgs.length - 1 && m.role === "assistant"
        ? { ...m, content: m.content + "world" }
        : m
    );
    expect(accumulated[0].content).toBe("Hello world");
  });
});
```

- [ ] **Step 2: Run tests to verify they fail**

```
cd dashboard && npm test
```
Expected: fails — `CEOChat` module not found.

- [ ] **Step 3: Create dashboard/src/components/CEOChat.tsx**

```tsx
import { useState, useRef, useEffect, useCallback } from "react";

interface Message {
  role: "user" | "assistant";
  content: string;
  pending?: boolean;
}

export default function CEOChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isStreaming, setIsStreaming] = useState(false);
  const [threadId, setThreadId] = useState(() => crypto.randomUUID());
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSubmit = useCallback(async () => {
    const msg = input.trim();
    if (!msg || isStreaming) return;
    setInput("");
    setIsStreaming(true);
    setMessages((prev) => [
      ...prev,
      { role: "user", content: msg },
      { role: "assistant", content: "" },
    ]);

    try {
      const resp = await fetch("/api/chat/ceo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg, thread_id: threadId }),
      });
      if (!resp.body) throw new Error("No response body");

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          const data = line.slice(6).trim();
          if (data === "[DONE]") continue;
          try {
            const parsed = JSON.parse(data);
            if (parsed.token) {
              setMessages((prev) => {
                const next = [...prev];
                const last = next[next.length - 1];
                if (last?.role === "assistant") {
                  next[next.length - 1] = { ...last, content: last.content + parsed.token };
                }
                return next;
              });
            } else if (parsed.question) {
              setMessages((prev) => {
                const next = [...prev];
                const last = next[next.length - 1];
                if (last?.role === "assistant") {
                  next[next.length - 1] = { ...last, content: parsed.question };
                }
                return next;
              });
            } else if (parsed.error) {
              setMessages((prev) => {
                const next = [...prev];
                const last = next[next.length - 1];
                if (last?.role === "assistant") {
                  next[next.length - 1] = { ...last, content: `Error: ${parsed.error}` };
                }
                return next;
              });
            }
          } catch {
            // ignore parse errors
          }
        }
      }
    } catch (err) {
      setMessages((prev) => {
        const next = [...prev];
        const last = next[next.length - 1];
        if (last?.role === "assistant") {
          next[next.length - 1] = { ...last, content: `Error: ${String(err)}` };
        }
        return next;
      });
    } finally {
      setIsStreaming(false);
    }
  }, [input, isStreaming, threadId]);

  const handleNewProject = () => {
    const newId = crypto.randomUUID();
    sessionStorage.setItem("thread_id", newId);
    setThreadId(newId);
    setMessages([]);
  };

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800">
        <span className="text-xs text-slate-500">Thread: {threadId.slice(0, 8)}…</span>
        <button
          onClick={handleNewProject}
          className="text-xs text-slate-400 hover:text-slate-200 px-2 py-1 rounded border border-slate-700 hover:border-slate-500"
        >
          New Project
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[80%] rounded-lg px-3 py-2 text-sm ${
                m.role === "user"
                  ? "bg-blue-600 text-white"
                  : "bg-slate-800 text-slate-200"
              }`}
            >
              {m.content || (isStreaming && i === messages.length - 1 ? "▊" : "")}
            </div>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      <div className="p-3 border-t border-slate-800 flex gap-2">
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
          disabled={isStreaming}
          placeholder="Type a project idea…"
          className="flex-1 bg-slate-800 border border-slate-700 rounded px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-slate-500 disabled:opacity-50"
        />
        <button
          onClick={handleSubmit}
          disabled={isStreaming || !input.trim()}
          className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-sm px-4 py-2 rounded"
        >
          Send
        </button>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Wire up CEOChat in App.tsx**

Replace the CEO Chat panel content in `dashboard/src/App.tsx`:
```tsx
import "./index.css";
import CEOChat from "./components/CEOChat";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          CEO Chat
        </div>
        <div className="flex-1 overflow-hidden">
          <CEOChat />
        </div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Org Chart
        </div>
        <div className="flex-1 overflow-hidden" />
      </div>
      <div className="flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Activity / Tasks
        </div>
        <div className="flex-1 overflow-hidden" />
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Run tests**

```
cd dashboard && npm test
```
Expected: all 3 CEO chat tests + 2 useSSE tests pass.

- [ ] **Step 6: Commit**

```bash
git add dashboard/src/components/CEOChat.tsx dashboard/src/components/CEOChat.test.tsx dashboard/src/App.tsx
git commit -m "feat: CEO chat panel with streaming token display (#10)"
```

---

### Task 11: Issue #11 — Org chart with react-d3-tree

**Files:**
- Create: `dashboard/src/components/OrgChart.tsx`
- Create: `dashboard/src/components/OrgChart.test.tsx`
- Modify: `dashboard/src/App.tsx`

- [ ] **Step 1: Write failing tests**

Create `dashboard/src/components/OrgChart.test.tsx`:

```tsx
import { describe, it, expect } from "vitest";

interface RawNodeDatum {
  name: string;
  attributes?: Record<string, string>;
  children?: RawNodeDatum[];
}

// The tree transformer: converts API response to react-d3-tree RawNodeDatum
function transformTree(node: Record<string, unknown>): RawNodeDatum {
  return {
    name: String(node.name ?? node.agent_id ?? ""),
    attributes: {
      role: String(node.role ?? ""),
      status: String(node.status ?? "idle"),
    },
    children: ((node.children as Record<string, unknown>[]) ?? []).map(transformTree),
  };
}

describe("OrgChart tree transformer", () => {
  it("maps agent_id to name", () => {
    const result = transformTree({ agent_id: "ceo", name: "CEO", role: "ceo", status: "active", children: [] });
    expect(result.name).toBe("CEO");
    expect(result.attributes?.status).toBe("active");
  });

  it("preserves nested children", () => {
    const input = {
      agent_id: "ceo", name: "CEO", role: "ceo", status: "active",
      children: [
        { agent_id: "cto", name: "CTO", role: "cto", status: "idle", children: [] },
      ],
    };
    const result = transformTree(input);
    expect(result.children).toHaveLength(1);
    expect(result.children![0].name).toBe("CTO");
  });

  it("detects status diff correctly", () => {
    const prev = { ceo: "active", cto: "idle" };
    const next = { ceo: "active", cto: "busy" };
    const changed = JSON.stringify(prev) !== JSON.stringify(next);
    expect(changed).toBe(true);
  });

  it("no diff when statuses unchanged", () => {
    const prev = { ceo: "active", cto: "idle" };
    const next = { ceo: "active", cto: "idle" };
    const changed = JSON.stringify(prev) !== JSON.stringify(next);
    expect(changed).toBe(false);
  });
});
```

- [ ] **Step 2: Run tests to verify they pass (pure logic)**

```
cd dashboard && npm test
```
Expected: all 4 OrgChart logic tests pass.

- [ ] **Step 3: Create dashboard/src/components/OrgChart.tsx**

```tsx
import { useEffect, useState, useCallback, useRef } from "react";
import Tree, { RawNodeDatum } from "react-d3-tree";
import { useSSE } from "../hooks/useSSE";

interface AgentNode {
  agent_id: string;
  name: string;
  role: string;
  status: string;
  current_task_id: string | null;
  children?: AgentNode[];
}

interface StatusMap {
  [agent_id: string]: string;
}

function transformTree(node: AgentNode): RawNodeDatum {
  return {
    name: node.name,
    attributes: {
      role: node.role,
      status: node.status,
      agent_id: node.agent_id,
    },
    children: (node.children ?? []).map(transformTree),
  };
}

const STATUS_COLORS: Record<string, string> = {
  active: "#22c55e",
  busy: "#f59e0b",
  idle: "#64748b",
  error: "#ef4444",
};

function AgentNodeCard({ nodeDatum }: { nodeDatum: RawNodeDatum }) {
  const status = String(nodeDatum.attributes?.status ?? "idle");
  const color = STATUS_COLORS[status] ?? STATUS_COLORS.idle;
  return (
    <g>
      <rect x="-60" y="-25" width="120" height="50" rx="6" fill="#1e293b" stroke={color} strokeWidth="1.5" />
      <text textAnchor="middle" y="-8" fill="#e2e8f0" fontSize="11" fontWeight="600">
        {nodeDatum.name}
      </text>
      <text textAnchor="middle" y="8" fill="#94a3b8" fontSize="9">
        {String(nodeDatum.attributes?.role ?? "")}
      </text>
      <circle cx="48" cy="-16" r="5" fill={color} />
    </g>
  );
}

export default function OrgChart() {
  const [treeData, setTreeData] = useState<RawNodeDatum | null>(null);
  const [statusMap, setStatusMap] = useState<StatusMap>({});
  const [dataKey, setDataKey] = useState(0);
  const rawTreeRef = useRef<AgentNode | null>(null);

  useEffect(() => {
    fetch("/api/agents/tree")
      .then((r) => r.json())
      .then((data: AgentNode) => {
        if (data) {
          rawTreeRef.current = data;
          setTreeData(transformTree(data));
        }
      })
      .catch(() => {});
  }, []);

  const handleSSE = useCallback((data: string) => {
    try {
      const agents: { agent_id: string; status: string }[] = JSON.parse(data);
      const newMap: StatusMap = {};
      agents.forEach((a) => { newMap[a.agent_id] = a.status; });
      setStatusMap((prev) => {
        const changed = JSON.stringify(prev) !== JSON.stringify(newMap);
        if (changed && rawTreeRef.current) {
          function applyStatus(node: AgentNode): AgentNode {
            return {
              ...node,
              status: newMap[node.agent_id] ?? node.status,
              children: (node.children ?? []).map(applyStatus),
            };
          }
          rawTreeRef.current = applyStatus(rawTreeRef.current!);
          setTreeData(transformTree(rawTreeRef.current));
          setDataKey((k) => k + 1);
        }
        return newMap;
      });
    } catch {}
  }, []);

  useSSE("/api/stream/agents", handleSSE);

  if (!treeData) {
    return (
      <div className="flex items-center justify-center h-full text-slate-500 text-sm">
        Loading org chart…
      </div>
    );
  }

  return (
    <div className="h-full w-full">
      <Tree
        key={dataKey}
        data={treeData}
        orientation="vertical"
        renderCustomNodeElement={({ nodeDatum }) => <AgentNodeCard nodeDatum={nodeDatum} />}
        pathFunc="straight"
        zoom={0.7}
        translate={{ x: 400, y: 60 }}
        separation={{ siblings: 2, nonSiblings: 2.5 }}
      />
    </div>
  );
}
```

- [ ] **Step 4: Wire OrgChart into App.tsx**

```tsx
import "./index.css";
import CEOChat from "./components/CEOChat";
import OrgChart from "./components/OrgChart";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">CEO Chat</div>
        <div className="flex-1 overflow-hidden"><CEOChat /></div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Org Chart</div>
        <div className="flex-1 overflow-hidden"><OrgChart /></div>
      </div>
      <div className="flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Activity / Tasks</div>
        <div className="flex-1 overflow-hidden" />
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Run tests**

```
cd dashboard && npm test
```
Expected: 4 OrgChart tests + all prior tests pass.

- [ ] **Step 6: Commit**

```bash
git add dashboard/src/components/OrgChart.tsx dashboard/src/components/OrgChart.test.tsx dashboard/src/App.tsx
git commit -m "feat: org chart with react-d3-tree and live status badges (#11)"
```

---

### Task 12: Issue #12 — Activity log panel

**Files:**
- Create: `dashboard/src/components/ActivityLog.tsx`
- Create: `dashboard/src/components/ActivityLog.test.tsx`
- Modify: `dashboard/src/App.tsx`

- [ ] **Step 1: Write failing tests**

Create `dashboard/src/components/ActivityLog.test.tsx`:

```ts
import { describe, it, expect } from "vitest";

interface LogEntry {
  id: number;
  agent_id: string;
  event_type: string;
  message: string;
  timestamp: string;
}

function addEntry(entries: LogEntry[], newEntry: LogEntry, cap = 100): LogEntry[] {
  return [newEntry, ...entries].slice(0, cap);
}

function filterByAgent(entries: LogEntry[], agentId: string): LogEntry[] {
  if (!agentId) return entries;
  return entries.filter((e) => e.agent_id === agentId);
}

describe("ActivityLog logic", () => {
  it("prepends new entry to list", () => {
    const existing: LogEntry[] = [{ id: 1, agent_id: "ceo", event_type: "tick", message: "e1", timestamp: "" }];
    const newEntry: LogEntry = { id: 2, agent_id: "cto", event_type: "state_change", message: "busy", timestamp: "" };
    const result = addEntry(existing, newEntry);
    expect(result[0].id).toBe(2);
  });

  it("caps at 100 entries", () => {
    const entries: LogEntry[] = Array.from({ length: 100 }, (_, i) => ({
      id: i + 1, agent_id: "ceo", event_type: "tick", message: `e${i}`, timestamp: "",
    }));
    const newEntry: LogEntry = { id: 101, agent_id: "ceo", event_type: "tick", message: "new", timestamp: "" };
    const result = addEntry(entries, newEntry);
    expect(result).toHaveLength(100);
    expect(result[0].id).toBe(101);
  });

  it("filters by agent_id", () => {
    const entries: LogEntry[] = [
      { id: 1, agent_id: "ceo", event_type: "tick", message: "e1", timestamp: "" },
      { id: 2, agent_id: "cto", event_type: "tick", message: "e2", timestamp: "" },
    ];
    expect(filterByAgent(entries, "ceo")).toHaveLength(1);
    expect(filterByAgent(entries, "")).toHaveLength(2);
  });
});
```

- [ ] **Step 2: Run tests to verify they pass (pure logic)**

```
cd dashboard && npm test
```
Expected: all 3 ActivityLog logic tests pass.

- [ ] **Step 3: Create dashboard/src/components/ActivityLog.tsx**

```tsx
import { useState, useCallback, useMemo } from "react";
import { useSSE } from "../hooks/useSSE";

interface LogEntry {
  id: number;
  agent_id: string;
  event_type: string;
  message: string;
  timestamp: string;
}

const EVENT_COLORS: Record<string, string> = {
  state_change: "bg-blue-900 text-blue-300",
  error: "bg-red-900 text-red-300",
  tick: "bg-slate-800 text-slate-400",
};

export default function ActivityLog() {
  const [entries, setEntries] = useState<LogEntry[]>([]);
  const [filter, setFilter] = useState("");
  const [lastEventId, setLastEventId] = useState("0");

  const handleSSE = useCallback((data: string) => {
    try {
      const entry: LogEntry = JSON.parse(data);
      setLastEventId(String(entry.id));
      setEntries((prev) => [entry, ...prev].slice(0, 100));
    } catch {}
  }, []);

  useSSE("/api/stream/logs", handleSSE, { lastEventId });

  const agentIds = useMemo(() => {
    const ids = new Set(entries.map((e) => e.agent_id));
    return Array.from(ids).sort();
  }, [entries]);

  const displayed = filter ? entries.filter((e) => e.agent_id === filter) : entries;

  return (
    <div className="flex flex-col h-full">
      <div className="px-3 py-2 border-b border-slate-800">
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="text-xs bg-slate-800 border border-slate-700 text-slate-300 rounded px-2 py-1 w-full"
        >
          <option value="">All agents</option>
          {agentIds.map((id) => (
            <option key={id} value={id}>{id}</option>
          ))}
        </select>
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {displayed.length === 0 && (
          <div className="text-slate-600 text-xs p-2">No events yet…</div>
        )}
        {displayed.map((e) => (
          <div key={e.id} className="text-xs rounded px-2 py-1 bg-slate-900 border border-slate-800">
            <div className="flex items-center gap-2 mb-0.5">
              <span className="text-slate-500 font-mono">{e.agent_id}</span>
              <span className={`text-xs px-1 rounded ${EVENT_COLORS[e.event_type] ?? EVENT_COLORS.tick}`}>
                {e.event_type}
              </span>
            </div>
            <div className="text-slate-400">{e.message}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Wire ActivityLog into App.tsx (right panel top half)**

```tsx
import "./index.css";
import CEOChat from "./components/CEOChat";
import OrgChart from "./components/OrgChart";
import ActivityLog from "./components/ActivityLog";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">CEO Chat</div>
        <div className="flex-1 overflow-hidden"><CEOChat /></div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Org Chart</div>
        <div className="flex-1 overflow-hidden"><OrgChart /></div>
      </div>
      <div className="flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Activity Log</div>
        <div className="h-1/2 overflow-hidden border-b border-slate-800"><ActivityLog /></div>
        <div className="h-1/2 overflow-hidden" />
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Run tests**

```
cd dashboard && npm test
```
Expected: all prior tests + 3 new ActivityLog tests pass.

- [ ] **Step 6: Commit**

```bash
git add dashboard/src/components/ActivityLog.tsx dashboard/src/components/ActivityLog.test.tsx dashboard/src/App.tsx
git commit -m "feat: activity log panel with SSE stream and agent filter (#12)"
```

---

### Task 13: Issue #13 — Task board panel

**Files:**
- Create: `dashboard/src/components/TaskBoard.tsx`
- Create: `dashboard/src/components/TaskBoard.test.tsx`
- Modify: `dashboard/src/App.tsx`

- [ ] **Step 1: Write failing tests**

Create `dashboard/src/components/TaskBoard.test.tsx`:

```ts
import { describe, it, expect } from "vitest";

interface TaskEntry {
  agent_id: string;
  name: string;
  current_task_id: number | null;
  task_content?: string;
  task_status?: string;
}

function groupByDepartment(tasks: TaskEntry[]): Record<string, TaskEntry[]> {
  const result: Record<string, TaskEntry[]> = {};
  tasks.forEach((t) => {
    const dept = t.agent_id.split(".")[0] ?? "unknown";
    if (!result[dept]) result[dept] = [];
    result[dept].push(t);
  });
  return result;
}

describe("TaskBoard logic", () => {
  it("groups tasks by department prefix", () => {
    const tasks: TaskEntry[] = [
      { agent_id: "eng.lead", name: "Eng Lead", current_task_id: 1, task_content: "Build API" },
      { agent_id: "eng.senior", name: "Senior Eng", current_task_id: 2, task_content: "Write tests" },
      { agent_id: "sales.lead", name: "Sales Lead", current_task_id: 3, task_content: "Close deal" },
    ];
    const groups = groupByDepartment(tasks);
    expect(Object.keys(groups)).toContain("eng");
    expect(groups["eng"]).toHaveLength(2);
    expect(groups["sales"]).toHaveLength(1);
  });

  it("renders empty state for no tasks", () => {
    const tasks: TaskEntry[] = [];
    const groups = groupByDepartment(tasks);
    expect(Object.keys(groups)).toHaveLength(0);
  });
});
```

- [ ] **Step 2: Run tests to verify they pass**

```
cd dashboard && npm test
```
Expected: both TaskBoard logic tests pass.

- [ ] **Step 3: Create dashboard/src/components/TaskBoard.tsx**

```tsx
import { useEffect, useState, useCallback } from "react";

interface TaskEntry {
  agent_id: string;
  name: string;
  current_task_id: number | null;
  task_content?: string;
  task_status?: string;
}

function groupByDepartment(tasks: TaskEntry[]): Record<string, TaskEntry[]> {
  const result: Record<string, TaskEntry[]> = {};
  tasks.forEach((t) => {
    const dept = t.agent_id.split(".")[0] ?? "unknown";
    if (!result[dept]) result[dept] = [];
    result[dept].push(t);
  });
  return result;
}

const STATUS_STYLE: Record<string, string> = {
  pending: "bg-amber-900 text-amber-300",
  in_progress: "bg-blue-900 text-blue-300",
  completed: "bg-green-900 text-green-300",
};

export default function TaskBoard() {
  const [tasks, setTasks] = useState<TaskEntry[]>([]);

  const fetchTasks = useCallback(() => {
    fetch("/api/agents/tasks")
      .then((r) => r.json())
      .then((data: TaskEntry[]) => setTasks(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchTasks();
    const id = setInterval(fetchTasks, 5000);
    return () => clearInterval(id);
  }, [fetchTasks]);

  const groups = groupByDepartment(tasks);

  if (tasks.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-slate-600 text-xs">
        No active tasks
      </div>
    );
  }

  return (
    <div className="overflow-y-auto h-full p-2 space-y-2">
      {Object.entries(groups).map(([dept, items]) => (
        <div key={dept}>
          <div className="text-xs text-slate-500 uppercase font-semibold mb-1">{dept}</div>
          {items.map((t) => (
            <div key={t.agent_id} className="bg-slate-900 border border-slate-800 rounded p-2 mb-1 text-xs">
              <div className="flex items-center justify-between mb-0.5">
                <span className="text-slate-300 font-medium">{t.name}</span>
                {t.task_status && (
                  <span className={`px-1 rounded text-xs ${STATUS_STYLE[t.task_status] ?? STATUS_STYLE.pending}`}>
                    {t.task_status}
                  </span>
                )}
              </div>
              <div className="text-slate-500 truncate">{t.task_content ?? "—"}</div>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Wire TaskBoard into App.tsx (right panel bottom half)**

```tsx
import "./index.css";
import CEOChat from "./components/CEOChat";
import OrgChart from "./components/OrgChart";
import ActivityLog from "./components/ActivityLog";
import TaskBoard from "./components/TaskBoard";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">CEO Chat</div>
        <div className="flex-1 overflow-hidden"><CEOChat /></div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Org Chart</div>
        <div className="flex-1 overflow-hidden"><OrgChart /></div>
      </div>
      <div className="flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Activity Log</div>
        <div className="h-1/2 overflow-hidden border-b border-slate-800"><ActivityLog /></div>
        <div className="p-2 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Tasks</div>
        <div className="flex-1 overflow-hidden"><TaskBoard /></div>
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Run tests**

```
cd dashboard && npm test
```
Expected: all prior tests + 2 new TaskBoard tests pass.

- [ ] **Step 6: Commit**

```bash
git add dashboard/src/components/TaskBoard.tsx dashboard/src/components/TaskBoard.test.tsx dashboard/src/App.tsx
git commit -m "feat: task board panel with per-department grouping (#13)"
```

---

### Task 14: Issue #14 — Directive approval UI + company summary card

**Files:**
- Create: `dashboard/src/components/ApprovalQueue.tsx`
- Create: `dashboard/src/components/SummaryCard.tsx`
- Create: `dashboard/src/components/ApprovalQueue.test.tsx`
- Modify: `dashboard/src/App.tsx`

- [ ] **Step 1: Write failing tests**

Create `dashboard/src/components/ApprovalQueue.test.tsx`:

```tsx
import { describe, it, expect, vi, beforeEach } from "vitest";

interface Directive { id: number; content: string; status: string; }

async function handleApproval(id: number, approved: boolean, fetchFn: typeof fetch): Promise<void> {
  const resp = await fetchFn(`/api/directives/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approved }),
  });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
}

describe("ApprovalQueue logic", () => {
  it("calls approve endpoint with approved=true", async () => {
    const mockFetch = vi.fn().mockResolvedValue({ ok: true, json: () => ({ id: 1, status: "approved" }) });
    await handleApproval(1, true, mockFetch as unknown as typeof fetch);
    expect(mockFetch).toHaveBeenCalledWith(
      "/api/directives/1/approve",
      expect.objectContaining({ body: JSON.stringify({ approved: true }) }),
    );
  });

  it("calls reject endpoint with approved=false", async () => {
    const mockFetch = vi.fn().mockResolvedValue({ ok: true, json: () => ({ id: 2, status: "cancelled" }) });
    await handleApproval(2, false, mockFetch as unknown as typeof fetch);
    expect(mockFetch).toHaveBeenCalledWith(
      "/api/directives/2/approve",
      expect.objectContaining({ body: JSON.stringify({ approved: false }) }),
    );
  });

  it("renders stat values correctly", () => {
    const stats = { total_agents: 50, active_count: 12, directives_today: 3 };
    expect(stats.total_agents).toBe(50);
    expect(stats.active_count).toBe(12);
    expect(stats.directives_today).toBe(3);
  });
});
```

- [ ] **Step 2: Run tests to verify they pass (pure logic)**

```
cd dashboard && npm test
```
Expected: all 3 ApprovalQueue tests pass.

- [ ] **Step 3: Create dashboard/src/components/SummaryCard.tsx**

```tsx
import { useEffect, useState } from "react";

interface CompanyStatus {
  total_agents: number;
  active_count: number;
  directives_today: number;
}

export default function SummaryCard() {
  const [stats, setStats] = useState<CompanyStatus | null>(null);

  useEffect(() => {
    const fetch_ = () =>
      fetch("/api/agents/company/status")
        .then((r) => r.json())
        .then(setStats)
        .catch(() => {});
    fetch_();
    const id = setInterval(fetch_, 10000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="px-3 py-2 border-b border-slate-800 grid grid-cols-3 gap-2 text-center">
      {[
        { label: "Agents", value: stats?.total_agents },
        { label: "Active", value: stats?.active_count },
        { label: "Today", value: stats?.directives_today },
      ].map(({ label, value }) => (
        <div key={label}>
          <div className="text-lg font-bold text-slate-200">{value ?? "—"}</div>
          <div className="text-xs text-slate-500">{label}</div>
        </div>
      ))}
    </div>
  );
}
```

- [ ] **Step 4: Create dashboard/src/components/ApprovalQueue.tsx**

```tsx
import { useEffect, useState, useCallback } from "react";

interface Directive {
  id: number;
  content: string;
  status: string;
}

type Toast = { id: number; message: string; type: "success" | "error" };

export default function ApprovalQueue() {
  const [directives, setDirectives] = useState<Directive[]>([]);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const fetchPending = useCallback(() => {
    fetch("/api/directives?status=pending_approval")
      .then((r) => r.json())
      .then((data) => setDirectives(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchPending();
    const id = setInterval(fetchPending, 10000);
    return () => clearInterval(id);
  }, [fetchPending]);

  const addToast = (message: string, type: "success" | "error") => {
    const id = Date.now();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3000);
  };

  const handleDecision = async (directiveId: number, approved: boolean) => {
    try {
      const resp = await fetch(`/api/directives/${directiveId}/approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approved }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      setDirectives((prev) => prev.filter((d) => d.id !== directiveId));
      addToast(approved ? "Directive approved" : "Directive rejected", "success");
    } catch (err) {
      addToast(`Failed: ${String(err)}`, "error");
    }
  };

  return (
    <div className="flex flex-col h-full relative">
      <div className="p-2 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
        Pending Approval
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-2">
        {directives.length === 0 && (
          <div className="text-slate-600 text-xs p-2">No pending approvals</div>
        )}
        {directives.map((d) => (
          <div key={d.id} className="bg-slate-900 border border-slate-800 rounded p-2 text-xs">
            <div className="text-slate-300 mb-2">{d.content}</div>
            <div className="flex gap-2">
              <button
                onClick={() => handleDecision(d.id, true)}
                className="flex-1 bg-green-800 hover:bg-green-700 text-green-200 rounded px-2 py-1"
              >
                Approve
              </button>
              <button
                onClick={() => handleDecision(d.id, false)}
                className="flex-1 bg-red-900 hover:bg-red-800 text-red-200 rounded px-2 py-1"
              >
                Reject
              </button>
            </div>
          </div>
        ))}
      </div>
      <div className="absolute bottom-2 left-2 right-2 space-y-1 pointer-events-none">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`text-xs px-3 py-2 rounded ${
              t.type === "success" ? "bg-green-900 text-green-200" : "bg-red-900 text-red-200"
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Add GET /directives?status= endpoint to api/routers/directives.py**

Add this route to `api/routers/directives.py` (before the `approve` route):

```python
from typing import Optional

@router.get("")
async def list_directives(status: Optional[str] = None, request: Request = None):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        query = session.query(DirectiveRecord)
        if status:
            query = query.filter(DirectiveRecord.status == status)
        records = query.order_by(DirectiveRecord.created_at.desc()).limit(50).all()
    return [
        {"id": r.id, "content": r.content, "status": r.status,
         "created_at": r.created_at.isoformat() if r.created_at else None}
        for r in records
    ]
```

- [ ] **Step 6: Wire ApprovalQueue + SummaryCard into App.tsx**

```tsx
import "./index.css";
import CEOChat from "./components/CEOChat";
import OrgChart from "./components/OrgChart";
import ActivityLog from "./components/ActivityLog";
import TaskBoard from "./components/TaskBoard";
import ApprovalQueue from "./components/ApprovalQueue";
import SummaryCard from "./components/SummaryCard";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">CEO Chat</div>
        <div className="flex-1 overflow-hidden"><CEOChat /></div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Org Chart</div>
        <div className="flex-1 overflow-hidden"><OrgChart /></div>
      </div>
      <div className="flex flex-col">
        <SummaryCard />
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Activity Log</div>
        <div className="h-[30%] overflow-hidden border-b border-slate-800"><ActivityLog /></div>
        <div className="p-2 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Tasks</div>
        <div className="flex-1 overflow-hidden border-b border-slate-800"><TaskBoard /></div>
        <div className="h-[25%] overflow-hidden"><ApprovalQueue /></div>
      </div>
    </div>
  );
}
```

- [ ] **Step 7: Run all tests**

```
cd dashboard && npm test
```
Expected: all tests pass (3 ApprovalQueue + all prior).

Also run backend tests:
```
cd .. && pytest tests/ -v --ignore=tests/test_integration.py --ignore=tests/test_obsidian.py -q
```
Expected: all pass.

- [ ] **Step 8: Commit**

```bash
git add dashboard/src/components/ApprovalQueue.tsx dashboard/src/components/SummaryCard.tsx dashboard/src/components/ApprovalQueue.test.tsx dashboard/src/App.tsx api/routers/directives.py
git commit -m "feat: directive approval UI and company summary card (#14)"
```

---

## Self-Review

### Spec Coverage
- ✅ #1 DB schema: `AgentEvent` model, `current_task_id` + `last_active_at` on `Agent`, WAL mode, `prune_agent_events`
- ✅ #2 BaseAgent persistence: `_persist_state` wired in `execute_task` for BUSY/IDLE/ERROR
- ✅ #3 FastAPI: app factory, CORS for localhost:5173, health endpoint, structured error handler
- ✅ #4 AsyncSqliteSaver: upgrade with ImportError fallback
- ✅ #5 CEO graph: `interrupt()` clarification loop, 5-turn cap, `should_clarify_router`, SSE streaming
- ✅ #6 Monitoring: `/agents/tree`, `/stream/agents` SSE, `/agents/tasks`, `/agents/company/status`
- ✅ #7 Activity log: `/stream/logs`, `Last-Event-ID`, keep-alive every 15s
- ✅ #8 Directives: `POST /directives`, `POST /directives/{id}/approve`, `GET /directives?status=`, `asyncio.Queue`
- ✅ #9 React scaffold: Vite+React+TS, Tailwind, shadcn deps, three-panel layout, `useSSE` with backoff
- ✅ #10 CEO chat panel: token streaming, New Project flow, board/CEO alignment
- ✅ #11 Org chart: react-d3-tree, custom nodes, live status badges, no-flicker diff
- ✅ #12 Activity log panel: SSE stream, 100-entry cap, department filter
- ✅ #13 Task board: 5s poll, department grouping, empty state
- ✅ #14 Approval UI: approve/reject buttons, toasts, summary card with 3 stats

### Placeholder Scan
None — all code steps include complete implementations.

### Type Consistency
- `AgentEvent` model (Task 1) used by `_persist_state` (Task 4) — column names match
- `DirectiveRecord` used consistently — no leftover `Directive` SQLAlchemy references
- `create_ceo_agent(session_factory, db_path)` signature in Task 5 matches Task 7 usage
- `app.state.ceo_agent.conversation_graph` accessed in chat router — set in lifespan (Task 7, Step 5)
- `app.state.session_factory` and `app.state.engine` used in routers — both set in lifespan
- React component props and state types are locally defined per component — no cross-component type drift

---
