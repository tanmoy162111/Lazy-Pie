# Stack Research: Solo AI Software Company

## Recommended Stack (confirmed 2025)

| Component | Recommended | Version | Rationale | Confidence |
|---|---|---|---|---|
| Orchestration API | FastAPI | 0.111+ | Async-native, Pydantic v2 built-in, fastest Python API framework | High |
| Task queue | Celery | 5.4+ | Mature, Redis broker support, retry/backoff built-in | High |
| Message broker | Redis | 7.x | Lowest latency for Celery; also serves as result backend | High |
| Claude SDK | anthropic | 0.28+ | Official SDK; tool_use blocks available on Sonnet 4.6 | High |
| Local LLM runtime | Ollama | latest | Native Windows installer; REST API; model swap via keep_alive=0 | High |
| Ollama Python client | ollama | 0.2.1+ | Official Python library; chat/pull/list endpoints | High |
| Settings management | pydantic-settings | 2.3+ | BaseSettings + .env loading; type-safe config | High |
| PDF generation | WeasyPrint | 62+ | HTML→PDF via Jinja2 templates; requires Linux libs (use in Docker) | High |
| Template engine | Jinja2 | 3.1+ | Used for invoice HTML and system prompt templates | High |
| Git operations | GitPython | 3.1+ | Programmatic git commit/push from Python | High |
| Process monitoring | psutil | 5.9+ | RAM RSS monitoring for watchdog | High |
| HTTP client | httpx | 0.27+ | Async HTTP for internal service calls | High |
| Frontend | Next.js | 14.x (TypeScript) | App Router or Pages Router; SSR for project status | High |
| Reverse proxy | nginx | alpine | Routes /api → :8000, / → :3000 | High |
| Containerisation | Docker Desktop + WSL2 | latest | Windows host; WSL2 backend required for Linux containers | High |
| CI/CD | GitHub Actions | — | Free tier; pytest + ruff on PR; approval-gated deploy | High |

## Ollama Model Availability (confirmed on public registry)

| Model key | Ollama tag | Size (Q4) | Status |
|---|---|---|---|
| Engineer + Reviewer | `qwen3:3b` | ~2.0 GB | ✅ Confirmed available |
| PRD / QA / DevOps | `phi4-mini` | ~2.5 GB | ✅ Confirmed available |
| Biz / Finance / Fallback | `smollm3:3b` | ~1.9 GB | ✅ Confirmed available |

## Structured Tool-Use with Anthropic SDK

The correct pattern for deterministic routing (2025):

```python
tools = [
    {
        "name": "route_task",
        "description": "Route a task to the correct department agent",
        "input_schema": {
            "type": "object",
            "properties": {
                "task_type": {"type": "string", "enum": ["prd","code_write","code_review","qa","devops","proposal","invoice","client_comms"]},
                "project_id": {"type": "string"},
                "payload": {"type": "object"}
            },
            "required": ["task_type", "project_id", "payload"]
        }
    }
]
response = client.messages.create(
    model="claude-sonnet-4-6",
    tools=tools,
    tool_choice={"type": "any"},  # forces tool use, never prose
    messages=[...]
)
# Extract tool_use blocks only:
tool_calls = [b for b in response.content if b.type == "tool_use"]
```

Key: `tool_choice={"type": "any"}` forces Claude to always call a tool — never returns plain text.

## Ollama Model Swap Pattern

```python
# Unload current model
ollama.chat(model=current, messages=[...], options={"num_predict": 1}, keep_alive=0)
# Load new model
ollama.pull(target)  # no-op if already downloaded
```

**Known issue (2025):** `keep_alive=0` via REST API works reliably. Python SDK `keep_alive` param may require passing as string `"0"` in some versions — test during Phase 2.

## Celery on Windows + Docker

- Run Celery workers **inside Docker (WSL2 Linux)** — not on Windows host directly
- `--pool=prefork` (default) works in Linux container; avoid `--pool=solo` for production
- Set `--concurrency=2` to stay within RAM budget
- Redis broker: use `redis://redis:6379/0` inside Docker network

## WeasyPrint in Docker

```dockerfile
RUN apt-get install -y libpango-1.0-0 libharfbuzz0b libpangoft2-1.0-0 libcairo2
```
Never run WeasyPrint on Windows host — missing system libs. Docker container is the correct runtime.

## What NOT to Use

| Avoid | Reason |
|---|---|
| LangChain for orchestration | Adds abstraction over direct Anthropic SDK; hides tool-use details; over-engineered for this use case |
| Free-text Claude responses for routing | Non-deterministic; hallucination-prone; replace with `tool_choice: any` |
| Celery on Windows host (not Docker) | Fork issues on Windows; use Linux container via WSL2 |
| SQLite for task state | Overkill; filesystem JSON is sufficient for single-user; SQLite adds migration complexity |
| WeasyPrint on Windows host | Missing system libs; Docker-only |
| ollama.generate() | Use ollama.chat() for consistent message format across all models |
