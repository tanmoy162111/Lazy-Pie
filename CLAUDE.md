<!-- GSD:project-start source:PROJECT.md -->
## Project

**Solo AI Software Company**

A fully autonomous AI software factory for a single owner. The owner describes a software idea in plain English via chat, and a team of specialised AI agents handles every downstream step — PRD writing, architecture, code generation, code review, QA, DevOps, deployment, and invoicing — with no manual coding required. The system runs on local Windows 11 hardware using a mix of local Ollama models and the Claude API.

**Core Value:** The owner sends one chat message and receives production-ready, tested, deployed software — interrupted only at 3 explicit approval checkpoints.

### Constraints

- **RAM:** 20GB total — max ~2.5GB per local model; one model loaded at a time; Docker + OS takes ~4GB
- **CPU:** No GPU — all local inference on CPU; 3B models chosen for ~20-30 tok/s speed
- **API cost:** Claude API only (already budgeted); no additional cloud model APIs
- **Platform:** Windows 11 with Docker Desktop + WSL2 — Linux install commands won't work natively
- **Concurrency:** Max 2 Celery workers to stay within RAM budget
<!-- GSD:project-end -->

<!-- GSD:stack-start source:research/STACK.md -->
## Technology Stack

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
# Extract tool_use blocks only:
## Ollama Model Swap Pattern
# Unload current model
# Load new model
## Celery on Windows + Docker
- Run Celery workers **inside Docker (WSL2 Linux)** — not on Windows host directly
- `--pool=prefork` (default) works in Linux container; avoid `--pool=solo` for production
- Set `--concurrency=2` to stay within RAM budget
- Redis broker: use `redis://redis:6379/0` inside Docker network
## WeasyPrint in Docker
## What NOT to Use
| Avoid | Reason |
|---|---|
| LangChain for orchestration | Adds abstraction over direct Anthropic SDK; hides tool-use details; over-engineered for this use case |
| Free-text Claude responses for routing | Non-deterministic; hallucination-prone; replace with `tool_choice: any` |
| Celery on Windows host (not Docker) | Fork issues on Windows; use Linux container via WSL2 |
| SQLite for task state | Overkill; filesystem JSON is sufficient for single-user; SQLite adds migration complexity |
| WeasyPrint on Windows host | Missing system libs; Docker-only |
| ollama.generate() | Use ollama.chat() for consistent message format across all models |
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

Conventions not yet established. Will populate as patterns emerge during development.
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

Architecture not yet mapped. Follow existing patterns found in the codebase.
<!-- GSD:architecture-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd:profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
