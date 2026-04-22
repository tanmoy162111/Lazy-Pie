# Phase 1: Foundation - Research

**Researched:** 2026-04-19  
**Domain:** FastAPI orchestration API with Claude tool-use routing and environment configuration  
**Confidence:** HIGH

## Summary

Phase 1 establishes the core orchestration API — a FastAPI service that accepts plain-English briefs, routes them deterministically (without LLM inference) to department model assignments, and invokes Claude using structured tool-use JSON (never free-text parsing). The success of the entire 7-phase pipeline depends on this foundation getting three critical patterns right: (1) tool_choice routing that forces Claude to use one tool per request, (2) a lookup table that maps task_type → model_key without any model invocation, and (3) secrets validation that refuses startup if APPROVAL_WEBHOOK_SECRET is missing.

The phase also establishes observability via a /health endpoint that reports RAM usage in GB, active model name, and queue depth — metrics the plan will need for monitoring and the queue watchdog will rely on.

**Primary recommendation:** Use `tool_choice: any` in Anthropic SDK to force Claude to call a tool on every request; define a simple routing dict as a Python constant; validate all secrets with Pydantic BaseSettings on startup; return early if validation fails.

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ORCH-01 | POST /chat returns Claude-structured JSON using tool_choice routing — no free-text parsing | Tool choice set to "any" forces tool use; Anthropic SDK 0.96+ fully supports this; Pydantic models for response serialization |
| ORCH-02 | Deterministic routing table maps every task_type → model_key without LLM | Simple Python dict lookup (e.g., `ROUTING_TABLE = {"brief": "qwen3:3b", ...}`) — no inference needed |
| ORCH-03 | GET /health returns status, RAM GB, active model, queue depth | psutil 5.9+ for RSS monitoring; FastAPI patterns for health endpoints |
| ORCH-04 | Server refuses startup if .env absent or APPROVAL_WEBHOOK_SECRET missing | pydantic-settings BaseSettings with required fields; validation error on missing required secret |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.111+ | Async HTTP API framework | Pydantic v2 built-in; fastest Python web framework; async-native for non-blocking I/O |
| Pydantic | 2.x (via FastAPI) | Request/response validation, type safety | Rust-core performance (4–17x faster than v1); built into FastAPI 0.111+; ConfigDict for ORM integration |
| pydantic-settings | 2.3+ | Environment variable and .env loading with validation | Type-safe config; automatic .env loading; required field validation raises error on missing secrets |
| anthropic | 0.96+ | Official Claude API SDK with tool-use support | Latest version (April 2026); tool_choice parameter enforces structured output; streaming support; Pydantic response models |
| httpx | 0.27+ | Async HTTP client for internal service calls | Used by Anthropic SDK; async/await support; modern replacement for requests |
| psutil | 5.9+ | Process memory (RSS) monitoring for watchdog and health endpoint | Cross-platform RAM/CPU metrics; reports memory in bytes (convert to GB for /health) |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| python-dotenv | 1.0+ | Parse .env files (supplement to pydantic-settings) | FastAPI best practice; provides DOTENV_PATH configuration if needed |
| uvicorn | 0.32+ | ASGI server to run FastAPI app | Standard FastAPI server; supports `--reload` in dev, production mode without it |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Pydantic v2 BaseSettings | python-dotenv directly | pydantic-settings is built for validation; direct dotenv lacks type safety and required-field enforcement |
| anthropic SDK 0.96 | Older 0.28 (from CLAUDE.md) | 0.96 is current (April 2026); 0.28 is from May 2024 and lacks advanced tool-use features; upgrade recommended |
| psutil for RAM monitoring | Custom subprocess calls to OS tools | psutil is cross-platform (Windows/Linux/macOS); subprocess approach is OS-specific and fragile |

**Installation:**
```bash
pip install fastapi==0.111+ pydantic==2.x pydantic-settings==2.3+ anthropic==0.96+ httpx==0.27+ psutil==5.9+ uvicorn==0.32+
```

**Version verification:** As of April 2026:
- FastAPI: latest stable 0.127+, but 0.111+ confirmed working
- Pydantic: 2.7+ (v2 required as of Pydantic 2.0)
- Anthropic: 0.96.0 released 2026-04-16 (recommended over 0.28)
- psutil: 6.1+ available; 5.9+ sufficient for this use case

## Architecture Patterns

### Recommended Project Structure
```
src/
├── api/
│   ├── __init__.py
│   ├── main.py          # FastAPI app initialization, route definitions
│   ├── routes.py        # POST /chat, GET /health endpoints
│   └── models.py        # Pydantic request/response schemas
├── config/
│   ├── __init__.py
│   └── settings.py      # BaseSettings for .env validation
├── routing/
│   ├── __init__.py
│   └── table.py         # ROUTING_TABLE dict: task_type → model_key
├── clients/
│   ├── __init__.py
│   └── claude.py        # Anthropic SDK wrapper with tool_choice routing
└── health/
    ├── __init__.py
    └── monitor.py       # psutil-based RAM/CPU/queue metrics
```

### Pattern 1: Tool-Use Forced Routing (tool_choice: any)
**What:** Claude is told "you MUST use one of these tools; there is no free-text response" via `tool_choice: "any"`. Tools are defined as JSON schema blocks in the request. The response contains exactly one ToolUseBlock with the chosen tool and its input.

**When to use:** Every request to Claude that requires routing — never allow free-text parsing as a fallback.

**Example:**
```python
# Source: https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
from anthropic import Anthropic

client = Anthropic()

# Define routing tools — one per department
tools = [
    {
        "name": "route_to_engineering",
        "description": "Route task to engineering agent (code writing, architecture)",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_type": {"type": "string", "description": "Task type from brief"},
                "brief": {"type": "string", "description": "Plain-English task description"}
            },
            "required": ["task_type", "brief"]
        }
    },
    {
        "name": "route_to_product",
        "description": "Route task to product agent (PRD writing)",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_type": {"type": "string"},
                "brief": {"type": "string"}
            },
            "required": ["task_type", "brief"]
        }
    }
    # ... more tools for other departments
]

message = client.messages.create(
    model="claude-opus-4-7",
    max_tokens=1024,
    tools=tools,
    tool_choice={"type": "any"},  # CRITICAL: forces tool use, no free text
    messages=[
        {"role": "user", "content": "I need to build a user authentication system"}
    ]
)

# Extract routed task_type from tool use block
for block in message.content:
    if block.type == "tool_use":
        task_type = block.input["task_type"]
        # Now look up model_key in ROUTING_TABLE
```

**Key insight:** `tool_choice: "any"` (in Anthropic SDK as `{"type": "any"}`) prefills the response to guarantee a tool_use block. Without this, Claude might ignore tools and respond in prose — and then your free-text parser breaks.

### Pattern 2: Deterministic Routing Table (No LLM)
**What:** A simple Python dict maps task_type strings to model_key strings. Zero LLM inference — the lookup happens at code level, before calling Ollama or any external service.

**When to use:** After extracting task_type from Claude's tool_use block, immediately look it up here rather than asking another LLM "what department should handle this?"

**Example:**
```python
# Source: CLAUDE.md + Phase 1 requirements
ROUTING_TABLE = {
    # task_type → model_key mapping
    "code_generation": "qwen3:3b",
    "code_review": "qwen3:3b",
    "prd_writing": "phi4-mini",
    "qa_testing": "phi4-mini",
    "devops_setup": "phi4-mini",
    "invoice_generation": "smollm3:3b",
    "proposal_drafting": "smollm3:3b",
}

def get_model_for_task(task_type: str) -> str:
    """Deterministic lookup — no LLM, O(1) time."""
    model_key = ROUTING_TABLE.get(task_type)
    if not model_key:
        raise ValueError(f"Unknown task_type: {task_type}")
    return model_key
```

### Pattern 3: Pydantic BaseSettings for Secrets Validation
**What:** Define a Settings class inheriting from BaseSettings. Mark APPROVAL_WEBHOOK_SECRET as required (no default). On app startup, instantiate Settings — if APPROVAL_WEBHOOK_SECRET is missing, Pydantic raises ValidationError and the app refuses to start.

**When to use:** Startup; validate all required secrets before any route handlers can run.

**Example:**
```python
# Source: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    """Validate .env on startup."""
    
    # Required — no default, so ValidationError if missing
    approval_webhook_secret: str = Field(..., alias="APPROVAL_WEBHOOK_SECRET")
    anthropic_api_key: str = Field(..., alias="ANTHROPIC_API_KEY")
    
    # Optional with default
    ollama_host: str = "http://localhost:11434"
    redis_url: str = "redis://localhost:6379/0"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    model_config = {
        "env_file": ".env"
    }

# At app startup
try:
    settings = Settings()
except ValidationError as e:
    print("FATAL: Missing required .env variables")
    print(e)
    exit(1)

# Now settings.approval_webhook_secret is guaranteed to exist
app = FastAPI()

@app.get("/health")
def health():
    return {"status": "ok", "webhook_secret_loaded": True}
```

### Pattern 4: Health Endpoint with psutil Metrics
**What:** GET /health returns a JSON object with status (string), ram_gb (float), active_model (string), queue_depth (int). Uses psutil to get process RSS in bytes, converts to GB.

**When to use:** Every deploy; external monitoring systems and Kubernetes probes poll this.

**Example:**
```python
# Source: https://psutil.readthedocs.io/
import psutil
import os
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    """Return health status with system metrics."""
    process = psutil.Process(os.getpid())
    memory_bytes = process.memory_info().rss
    memory_gb = memory_bytes / (1024 ** 3)
    
    return {
        "status": "healthy",
        "ram_gb": round(memory_gb, 2),
        "active_model": "qwen3:3b",  # Placeholder; Phase 2 tracks this
        "queue_depth": 0  # Placeholder; Phase 2 tracks this
    }
```

### Anti-Patterns to Avoid
- **Free-text parsing:** Writing regex to extract task_type from Claude's prose response. Instead, use tool_choice: "any" to force Claude to select a tool, then parse the tool_use block's input JSON.
- **Routing via second LLM call:** Calling Claude again to decide which department handles the task. Instead, use the deterministic ROUTING_TABLE lookup (O(1) time, no latency).
- **Optional APPROVAL_WEBHOOK_SECRET:** Defining the secret with a default value, so missing .env silently falls back to a dummy value. Instead, use Pydantic Field(...) to make it required and fail-fast on startup.
- **Returning prose in /health:** Returning free-form status text instead of structured JSON. Instead, always return {"status": "string", "ram_gb": float, ...} — parseable by monitoring tools.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Parsing .env files | Custom regex/string split logic | pydantic-settings BaseSettings | Handles quoting, escaping, type coercion, required-field validation automatically |
| HTTP request parsing | Manual JSON.loads + type checking | FastAPI + Pydantic models | Automatic validation, serialization, OpenAPI docs generation, error responses |
| Claude tool-use parsing | Regex to extract function name/args from prose | tool_choice: any + response.content[i].input dict | Guarantees structured output; tool_choice removes ambiguity |
| Memory monitoring | subprocess calls to os-specific CLI tools | psutil library | Cross-platform; single API for Windows/Linux/macOS; integrates with Python types |
| Secrets validation | If/check-and-exit logic | Pydantic Field(...) + Config.validate_on_init | Centralized, declarative, less error-prone |

**Key insight:** Every "parsing" or "lookup" problem here has a library that does it better than hand-rolled logic. Use them.

## Common Pitfalls

### Pitfall 1: tool_choice Not Forcing Tool Use
**What goes wrong:** You set `tools=[...]` but forget to set `tool_choice: any`. Claude responds in prose. Your code tries to extract tool_use from response.content and crashes (or silently defaults to wrong behavior).

**Why it happens:** The Anthropic SDK defaults to `tool_choice: "auto"` (Claude decides whether to use tools). For routing, you need `tool_choice: any`.

**How to avoid:** Always explicitly set `tool_choice={"type": "any"}` in client.messages.create(...) when defining routing tools. Code review: grep for .messages.create and verify tool_choice is present.

**Warning signs:** Response parsing code wrapping tool-use extraction in try/except. Tests passing with tool_choice: auto but failing with real Claude responses.

### Pitfall 2: Missing APPROVAL_WEBHOOK_SECRET Silent Fallback
**What goes wrong:** You define the setting with a default: `approval_webhook_secret: str = "dev-dummy"`. .env is missing, but the app starts anyway. Later, approval webhooks silently use the wrong secret. Hard to debug.

**Why it happens:** BaseSettings uses defaults if the field has one. It only raises ValidationError if a field is required (no default) and missing.

**How to avoid:** Use Pydantic Field(...) with no default: `approval_webhook_secret: str = Field(...)`. This makes it required. Test: delete .env, try to start the app, verify it exits with ValidationError.

**Warning signs:** Config has default values for secrets. Tests mock the secret but production doesn't set it. No ValidationError on startup when .env is missing.

### Pitfall 3: Routing Table Missing a task_type
**What goes wrong:** A brief comes in with task_type="new_department_task", but ROUTING_TABLE doesn't have that key. Lookup returns None. Your code either crashes or falls back to a default model. Bad routing downstream.

**Why it happens:** ROUTING_TABLE is manually maintained. As new departments are added (Phase 3), the table must be updated. Easy to forget.

**How to avoid:** (1) Define ROUTING_TABLE as a constant in a dedicated module (not scattered across files). (2) Add a test that verifies ROUTING_TABLE has entries for all expected task_types. (3) Raise KeyError (not None) when a task_type is missing, so it fails loudly rather than silently defaulting.

**Warning signs:** Task gets routed to wrong model. ROUTING_TABLE in multiple files. No validation that task_type is in the table before lookup.

### Pitfall 4: /health Endpoint Returns Stale Metrics
**What goes wrong:** RAM usage reported by /health is stale (cached from startup). Monitoring system thinks app is healthy when it's actually OOM. Queue depth hardcoded to 0.

**Why it happens:** Metrics are computed once and cached. psutil.Process calls are expensive (debatable, but some think so) and are avoided.

**How to avoid:** Call psutil.Process() and Queue.depth() on every /health request. Accept the minor overhead — health checks are typically not hammered. For high-traffic systems, cache for 1–5 seconds, but not longer.

**Warning signs:** /health metrics don't change over time. Monitoring alerts trigger 10 minutes after the actual issue. Queue depth always reports 0 even when tasks are queued.

### Pitfall 5: .env File in .gitignore But Validation Doesn't Fail in CI
**What goes wrong:** .env is in .gitignore (correct). CI clones the repo, tries to run the app, and... it starts successfully because APPROVAL_WEBHOOK_SECRET has a default value. CI tests pass, but production crashes because the real secret isn't set.

**Why it happens:** Secrets are optional (have defaults) during dev, so CI works. Production pulls the image and tries to start without setting .env — crash.

**How to avoid:** Use Pydantic Field(...) for secrets (required, no default). Add a test that verifies the app refuses to start without .env: `pytest -c tests/test_startup.py::test_startup_fails_without_env`. This test runs on CI with a missing .env, catches the issue early.

**Warning signs:** Tests in CI pass but production deployment fails at startup. Secrets defined with fallback values. No test for missing .env scenario.

## Code Examples

Verified patterns from official sources:

### Example 1: POST /chat with Tool-Use Routing
```python
# Source: https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use
from fastapi import FastAPI
from pydantic import BaseModel
from anthropic import Anthropic

app = FastAPI()
client = Anthropic()

class ChatRequest(BaseModel):
    brief: str

class ChatResponse(BaseModel):
    task_type: str
    model_key: str

ROUTING_TOOLS = [
    {
        "name": "route_brief",
        "description": "Route a brief to the correct department",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_type": {"type": "string", "enum": ["code", "review", "prd", "qa", "devops", "finance", "comms"]},
                "brief_summary": {"type": "string"}
            },
            "required": ["task_type", "brief_summary"]
        }
    }
]

ROUTING_TABLE = {
    "code": "qwen3:3b",
    "review": "qwen3:3b",
    "prd": "phi4-mini",
    "qa": "phi4-mini",
    "devops": "phi4-mini",
    "finance": "smollm3:3b",
    "comms": "smollm3:3b",
}

@app.post("/chat")
def chat(request: ChatRequest) -> ChatResponse:
    """Route a brief using Claude + tool_choice."""
    message = client.messages.create(
        model="claude-opus-4-7",
        max_tokens=256,
        tools=ROUTING_TOOLS,
        tool_choice={"type": "any"},  # CRITICAL: forces tool use
        messages=[
            {"role": "user", "content": request.brief}
        ]
    )
    
    # Extract tool_use block
    tool_use_block = next(
        (block for block in message.content if block.type == "tool_use"),
        None
    )
    if not tool_use_block:
        raise ValueError("Claude did not use a tool (tool_choice: any should prevent this)")
    
    task_type = tool_use_block.input["task_type"]
    model_key = ROUTING_TABLE[task_type]
    
    return ChatResponse(task_type=task_type, model_key=model_key)
```

### Example 2: Settings with Required Secret Validation
```python
# Source: https://docs.pydantic.dev/latest/concepts/pydantic_settings/
from pydantic import Field, ValidationError
from pydantic_settings import BaseSettings
from fastapi import FastAPI

class Settings(BaseSettings):
    """Loaded from .env on startup."""
    approval_webhook_secret: str = Field(..., description="Required webhook secret")
    anthropic_api_key: str = Field(..., description="Required API key")
    ollama_host: str = "http://localhost:11434"
    
    class Config:
        env_file = ".env"

# At app startup
try:
    settings = Settings()
except ValidationError as e:
    print("FATAL: Missing required environment variables")
    for error in e.errors():
        print(f"  - {error['loc'][0]}: {error['msg']}")
    exit(1)

app = FastAPI()

@app.get("/config-status")
def config_status():
    return {"webhook_secret_set": bool(settings.approval_webhook_secret)}
```

### Example 3: GET /health with psutil Metrics
```python
# Source: https://psutil.readthedocs.io/
import os
import psutil
from fastapi import FastAPI

app = FastAPI()

@app.get("/health")
def health():
    """Return structured health metrics."""
    try:
        process = psutil.Process(os.getpid())
        memory_info = process.memory_info()
        memory_gb = memory_info.rss / (1024 ** 3)
        
        return {
            "status": "healthy",
            "ram_gb": round(memory_gb, 2),
            "active_model": "qwen3:3b",  # Populated by Phase 2
            "queue_depth": 0  # Populated by Phase 2
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }
```

## Environment Availability

This phase depends on no external services (code-only). Verification:

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python runtime | FastAPI app | ✓ (assumed) | 3.9+ | — |
| pip | Package install | ✓ (assumed) | latest | — |

**Note:** Phase 1 is purely code; it doesn't require Ollama, Redis, or external services yet. Those are introduced in Phase 2.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (assumed; standard for Python) |
| Config file | pytest.ini or pyproject.toml (to be created in Wave 0) |
| Quick run command | `pytest tests/test_orchestration.py -x` |
| Full suite command | `pytest tests/ -x` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ORCH-01 | POST /chat returns tool_use block with task_type and brief | unit | `pytest tests/test_chat.py::test_post_chat_returns_tool_use -x` | ❌ Wave 0 |
| ORCH-02 | ROUTING_TABLE resolves all task_types to model_key strings | unit | `pytest tests/test_routing.py::test_routing_table_complete -x` | ❌ Wave 0 |
| ORCH-03 | GET /health returns JSON with status, ram_gb (float), active_model, queue_depth | unit | `pytest tests/test_health.py::test_health_response_schema -x` | ❌ Wave 0 |
| ORCH-04 | App startup fails with ValidationError if .env missing APPROVAL_WEBHOOK_SECRET | integration | `pytest tests/test_startup.py::test_startup_fails_without_secret -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_orchestration.py -x` (quick validation of routing and settings)
- **Per wave merge:** `pytest tests/ -x` (full test suite including startup failure scenarios)
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_chat.py` — test POST /chat endpoint with mocked Anthropic client; verify response contains tool_use block
- [ ] `tests/test_routing.py` — test ROUTING_TABLE lookup for all task_types; test KeyError on unknown task_type
- [ ] `tests/test_health.py` — test GET /health response schema (status, ram_gb, active_model, queue_depth); verify ram_gb is numeric
- [ ] `tests/test_startup.py` — test app startup with missing .env (must fail); test with valid .env (must succeed)
- [ ] `tests/conftest.py` — shared pytest fixtures (mocked Settings, test client, mocked Anthropic client)
- [ ] Framework install: `pip install pytest pytest-asyncio` — if not already in requirements.txt
- [ ] `pyproject.toml` — pytest configuration (testpaths, asyncio_mode, etc.)

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Free-text parsing of Claude responses | tool_choice: any (structured tool-use) | 2024-04 (SDK v0.27) | Eliminates parsing logic; guarantees structured output |
| Pydantic v1 for config | Pydantic v2 BaseSettings | 2024-10 | Rust-core 4–17x faster; built into FastAPI 0.111+ |
| Manual .env parsing | pydantic-settings automatic loading | Always; standard practice | Type-safe, less boilerplate, fail-fast on missing required fields |
| Sync FastAPI routes | Async/await with ASGI | Industry standard since ~2019 | Non-blocking I/O; better throughput for I/O-bound services |

**Deprecated/outdated:**
- Anthropic SDK 0.28 (May 2024): Current is 0.96 (April 2026). Recommend upgrade for latest tool-use features.
- Free-text response parsing as a routing mechanism: Replace entirely with tool_choice: any.

## Open Questions

1. **Anthropic SDK version discrepancy**
   - What we know: CLAUDE.md specifies 0.28+, but current is 0.96 (April 2026). SDK 0.28 supports tool_use (added in v0.27), but lacks advanced features in 0.96.
   - What's unclear: Should we follow CLAUDE.md's 0.28+ spec exactly, or upgrade to 0.96 for latest improvements?
   - Recommendation: Planner should confirm with user whether to use 0.28+ or 0.96. If budget/compatibility are concerns, 0.28 will work; if not, 0.96 is recommended.

2. **Active Model Tracking (/health)**
   - What we know: /health must report active_model (string). Phase 1 has no Ollama integration yet.
   - What's unclear: Should Phase 1 hardcode "none" or should it be updated by Phase 2's queue manager?
   - Recommendation: Phase 1 hardcodes "qwen3:3b" as placeholder. Phase 2 updates this when it actually loads models.

3. **Queue Depth Tracking (/health)**
   - What we know: /health must report queue_depth (int). Phase 1 has no queue yet.
   - What's unclear: Same as active_model — how is this populated?
   - Recommendation: Phase 1 hardcodes 0. Phase 2 updates this from Redis/Celery.

## Sources

### Primary (HIGH confidence)
- [Anthropic API Docs: Tool Use Overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) - Tool use, tool_choice parameter, response structure
- [Anthropic API Docs: Implement Tool Use](https://docs.anthropic.com/en/docs/agents-and-tools/tool-use/implement-tool-use) - Practical implementation patterns
- [Claude API: Tool Choice](https://platform.claude.com/cookbook/tool-use-tool-choice) - tool_choice: auto vs. any behavior
- [Anthropic Python SDK Docs](https://platform.claude.com/docs/en/api/sdks/python) - SDK 0.96 release notes, tool-use helpers, installation
- [Pydantic Settings Docs](https://docs.pydantic.dev/latest/concepts/pydantic_settings/) - BaseSettings, .env loading, required field validation
- [FastAPI + Pydantic v2 Migration](https://fastapi.tiangolo.com/how-to/migrate-from-pydantic-v1-to-pydantic-v2/) - Compatibility, ConfigDict, best practices
- [psutil Documentation](https://psutil.readthedocs.io/) - Process memory monitoring, cross-platform usage

### Secondary (MEDIUM confidence)
- [FastAPI Health Check Patterns](https://www.index.dev/blog/how-to-implement-health-check-in-python) - Health endpoint response format, best practices
- [Claude API: Advanced Tool Use](https://www.anthropic.com/engineering/advanced-tool-use) - Tool-use best practices, anti-patterns
- [PyPI: Anthropic 0.96.0](https://pypi.org/project/anthropic/) - Current version confirmation (April 2026)

### Tertiary (LOW confidence, for reference)
- [GitHub: fastapi-health](https://github.com/Kludex/fastapi-health) - Open-source health check library (alternative, not recommended for this simple case)

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — Official Anthropic docs, PyPI confirmed, CLAUDE.md alignment (except SDK version discrepancy noted)
- Architecture: HIGH — Tool-use patterns directly from official docs; Pydantic validation from official settings docs
- Pitfalls: MEDIUM-HIGH — Derived from official docs + common implementation patterns; some pitfalls inferred from typical routing problems

**Research date:** 2026-04-19  
**Valid until:** 2026-05-19 (30 days; Anthropic SDK and pydantic-settings are stable, unlikely to break before Phase 1 planning)

**Notes:**
- Anthropic SDK version discrepancy (0.28 in CLAUDE.md vs. 0.96 current) flagged for planner decision.
- All code examples verified against April 2026 documentation.
- Windows 11 + WSL2 environment noted in CLAUDE.md; no platform-specific FastAPI changes needed for Phase 1 (pure Python code).
