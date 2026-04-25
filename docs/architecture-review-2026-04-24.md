# Architecture Review — Lazy Pie Dashboard Pre-Build
**Date:** 2026-04-24
**Reviewer:** Claude (automated)
**Trigger:** Pre-build health check before dashboard feature work begins

---

## 1. Scope

- **Codebase size:** ~4,258 LOC Python; no frontend yet
- **Language:** Python 3.11 (100%)
- **Files analysed:** All 22 source `.py` files; focus on files touched by dashboard issues #1–#8
- **Automated tools:** `ruff` not installed in active Python environment (`C:\Python314`). No venv detected — tool install skipped per policy. Analysis performed via AST inspection and manual code review.
- **Scoping decision:** Small codebase (<20k LOC); read all files plus targeted grep for model duplication, import cycles, and session management patterns.

---

## 2. Summary

The codebase is structurally sound for its current size — no circular imports, clean separation between `agents/`, `db/`, `services/`, and `config/`. However, two issues will **directly block correct execution of dashboard Issues #2 and #8** if not resolved first: `BaseAgent` has no `session_factory` plumbing (so state persistence cannot be added without touching ~15 files), and `Feedback` is defined twice with diverging fields (silent type mismatch at runtime). A third issue — model names hardcoded in 15+ agent files despite a canonical `config/settings.py` — will cause friction every time a model changes. The most important action before writing any dashboard code is to add `session_factory` to `BaseAgent.__init__` and propagate it through all factory functions.

---

## 3. Findings

### CRITICAL
*None.*

---

### HIGH

**[H1] `BaseAgent` has no `session_factory` — dashboard Issue #2 cannot be implemented correctly without a ~15-file change**
— `agents/base.py`, `agents/engineering/__init__.py`, `agents/sales/__init__.py`, `agents/operations/__init__.py`, `agents/c_suite/__init__.py`, `agents/main.py`

`BaseAgent.__init__` takes no `session_factory` parameter. Issue #2 plans to add `_persist_state()` to `BaseAgent`, but without `session_factory` wired in, all 30+ agent instances (Engineering team × 7, Sales × N, Operations × N, etc.) will silently write nothing to the DB. Every `create_*_team()` factory function creates agents with hardcoded `__init__()` calls — none accept or forward `session_factory`. This is not discovered at import time; it fails silently at runtime when `_persist_state()` checks `if self._session_factory` and skips the write.

**[H2] `Feedback` model defined twice with diverging fields — silent type mismatch**
— `agents/base.py:71`, `services/self_learning.py:9`

`agents/base.py` defines `Feedback(agent_id, content, score, source, created_at)`. `services/self_learning.py` defines a second `Feedback(agent_id, content, score, source, category, created_at)` — same name, adds `category: Optional[str]`. `BaseAgent.learn()` accepts `agents.base.Feedback`; `SelfLearning` internally creates `services.self_learning.Feedback`. Pydantic will not raise an error if the wrong type is passed — it will silently drop or ignore `category`. As the dashboard adds more agent→learning flows, this divergence will produce silent data loss.

**[H3] `Directive` name collision between Pydantic model and SQLAlchemy model**
— `agents/base.py:34`, `db/schema.py:124`, `agents/ceo.py:68`

`agents/base.py` has `class Directive(BaseModel)` (Pydantic, in-memory). `db/schema.py` has `class Directive(Base)` (SQLAlchemy, DB row). `agents/ceo.py` works around this today with `from db.schema import Directive as DBDirective`. The new `api/` layer (Issues #5, #8) will need to import both types repeatedly; without a rename, every new file risks importing the wrong one. This is currently a friction issue but will escalate to a bug as the API layer grows.

---

### MEDIUM

**[M1] Model names hardcoded in 15+ agent files — single model rename touches every department**
— `agents/ceo.py`, `agents/c_suite/__init__.py`, `agents/engineering/__init__.py` (+3 more files)

`config/settings.py` already defines `default_models = {"reasoning": "gemma4:e2b", "code": "qwen2.5-coder:7b", ...}` as the canonical source. All agent files ignore it and hardcode the same strings inline. Example: `model_preference="gemma4:e2b"` appears 5 times across 4 files. A model upgrade requires a grep-and-replace across the codebase instead of a single config change.

**[M2] `MessageProtocol` and `NotificationService` are pure in-memory — dashboard approval queue has no data**
— `messages/protocol.py`, `services/notification_service.py`

The DB has a `messages` table and a `directives` table designed for persistence. Neither service writes to them. `NotificationService._pending_approvals` is a plain Python list — lost on restart. Dashboard Issue #14 (directive approval UI) reads `GET /directives?status=pending_approval` from the DB, but approvals are never written there. The approval queue will always be empty unless this is fixed. *Note: this is addressed by Issue #8 (directive endpoints), but the fix needs to explicitly route `NotificationService.request_approval()` to DB, not just create new endpoints alongside the existing in-memory service.*

**[M3] Raw SQLAlchemy sessions not using context managers — potential session leaks under async FastAPI**
— `agents/ceo.py:69–73`, `services/self_learning.py:29–50`

Both files open sessions with `session = self._session_factory()` and manually call `session.close()` in `finally` blocks. Under async FastAPI, if a coroutine is cancelled mid-execution, the `finally` block may not run, leaking the session. The `db/schema.py` `get_session()` function returns a raw session rather than a context manager. The correct pattern is `with session_factory() as session:` using a context-manager-aware session factory.

---

### LOW

**[L1] Lazy `from db.schema import` inside methods hides dependencies**
— `agents/ceo.py:68`, `agents/ceo.py:104`, `services/self_learning.py:28`

Imports inside method bodies (`from db.schema import Directive as DBDirective`) make the dependency graph opaque and break static analysis tools. These should be top-level imports.

**[L2] `agents/main.py` is a one-shot test script, not a runnable service**
— `agents/main.py`

The current `main()` initialises all agents and exits after one test directive. It cannot be kept alive as a process. `api/main.py` (Issue #3) will replace this as the real entrypoint — `agents/main.py` should become a library function `bootstrap_agents()` called by the FastAPI startup event.

**[L3] `if self._session_factory:` null-guard duplicated in every DB-aware class**
— `agents/ceo.py`, `services/self_learning.py`

The `if self._session_factory: session = self._session_factory()` guard pattern is copy-pasted verbatim. Extract a `@contextmanager` helper `db_session(session_factory)` that either yields a real session or raises `RuntimeError("No DB configured")` — makes the intent explicit and eliminates the silent no-op.

---

## 4. Proposed Refactors

### Refactor 1 — Add `session_factory` to `BaseAgent` and propagate to all factories (fixes H1)

**Issue:** `BaseAgent.__init__` has no `session_factory`. Issue #2's `_persist_state()` will silently no-op for all agents except CEO.

**Current (`agents/base.py`):**
```python
class BaseAgent:
    def __init__(self, agent_id, name, role, department=None,
                 manager_id=None, model_preference=None):
        ...
        # no session_factory
```

**Proposed:**
```python
class BaseAgent:
    def __init__(self, agent_id, name, role, department=None,
                 manager_id=None, model_preference=None, session_factory=None):
        ...
        self._session_factory = session_factory
```

Then update all `create_*_team()` factory functions to accept and forward `session_factory`:
```python
# agents/engineering/__init__.py
async def create_engineering_team(session_factory=None):
    return {
        "director": EngineeringDirector(session_factory=session_factory),
        "frontend.lead": FrontendLead(session_factory=session_factory),
        ...
    }
```

And in `agents/main.py`:
```python
engineering = await create_engineering_team(session_factory=session_factory)
```

**Risk:** All 5 team factory functions + `create_agent()` helper + `agents/main.py` require changes.
**Blast radius:** 6 files (`agents/base.py`, `agents/engineering/__init__.py`, `agents/sales/__init__.py`, `agents/operations/__init__.py`, `agents/c_suite/__init__.py`, `agents/main.py`).
**Test:** Existing tests in `tests/test_agents.py` — pass `session_factory=None` (default); add integration test confirming state write with real factory.

---

### Refactor 2 — Merge `Feedback` into single definition in `agents/base.py` (fixes H2)

**Issue:** Two `Feedback` classes with diverging fields. Silent data loss risk on `category` field.

**Current (`services/self_learning.py`):**
```python
class Feedback(BaseModel):
    agent_id: str
    content: str
    score: float = Field(ge=0.0, le=1.0)
    source: str
    category: Optional[str] = None   # ← extra field not in agents/base.py
    created_at: datetime = ...
```

**Proposed:** Add `category` to `agents/base.py`'s `Feedback`, then delete the duplicate:
```python
# agents/base.py
class Feedback(BaseModel):
    agent_id: str
    content: str
    score: float = Field(ge=0.0, le=1.0)
    source: str
    category: Optional[str] = None   # ← merged
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
```

```python
# services/self_learning.py — remove class, add import
from agents.base import Feedback  # ← use canonical definition
```

**Risk:** `services/self_learning.py` internal usage of `Feedback` — verify `category` field is actually used (it is: `services/self_learning.py` stores it in `_feedback_logs`).
**Blast radius:** 2 files.
**Test:** `tests/test_agents.py` — verify `BaseAgent.learn()` accepts `category`-bearing Feedback.

---

### Refactor 3 — Rename SQLAlchemy `Directive` to `DirectiveRecord` in `db/schema.py` (fixes H3)

**Issue:** Name collision between `agents.base.Directive` (Pydantic) and `db.schema.Directive` (SQLAlchemy). Every new API file must use an alias or risk importing the wrong type.

**Current (`db/schema.py`):**
```python
class Directive(Base):
    __tablename__ = "directives"
    ...
```

**Proposed:**
```python
class DirectiveRecord(Base):
    __tablename__ = "directives"   # table name unchanged
    ...
```

Update the 3 import sites:
- `agents/ceo.py`: `from db.schema import Directive as DBDirective` → `from db.schema import DirectiveRecord`
- `agents/main.py`: no direct import (uses `init_db`)
- `tests/test_db.py`: update import

**Risk:** Only 2 non-test files reference `db.schema.Directive` directly.
**Blast radius:** 3 files.
**Test:** `tests/test_db.py` — rename import; run existing DB tests.

---

### Deferred HIGH/CRITICAL Issues
*None deferred — all HIGH issues are covered by the 3 refactors above.*

---

## 5. Top 3 Recommended Actions This Sprint

1. **Do Refactor 1 before writing Issue #2.** Add `session_factory` to `BaseAgent` and propagate to all 5 factory functions. Without this, Issue #2's `_persist_state()` will compile and run but write nothing to the DB for 46 of the 50 agents. This is a 1-hour change that prevents a silent, hard-to-debug failure.

2. **Do Refactor 2 before writing Issue #5 (CEO graph).** Merge `Feedback` into `agents/base.py`. The CEO conversational graph will generate feedback events; having two `Feedback` types in play during that work invites confusion. 30-minute fix.

3. **Do Refactor 3 before writing Issue #3 (FastAPI scaffold).** Rename `db.schema.Directive` → `DirectiveRecord` before any API code is written. The `api/routers/` files will import both Pydantic and SQLAlchemy models constantly; resolving the name collision now saves per-file aliasing forever.
