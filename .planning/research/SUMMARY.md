# Research Summary: Solo AI Software Company

## Stack Verdict

All planned stack choices are validated. No substitutions needed.

| Layer | Choice | Status |
|---|---|---|
| Orchestration API | FastAPI 0.111+ | ✅ Confirmed |
| Task queue | Celery 5.4+ + Redis 7 | ✅ Confirmed |
| Claude routing | `tool_choice: any` (never free text) | ✅ Confirmed pattern |
| Local inference | Ollama (native Windows) | ✅ Confirmed |
| qwen3:3b | Engineer + Reviewer | ✅ On Ollama registry |
| phi4-mini | PRD + QA + DevOps | ✅ On Ollama registry |
| smollm3:3b | Biz + Finance + Fallback | ✅ On Ollama registry |
| PDF | WeasyPrint in Docker only | ✅ Confirmed pattern |
| Frontend | Next.js 14 + polling | ✅ Confirmed |
| Config | pydantic-settings (separate package) | ✅ Confirmed |

## Table Stakes

These must work or the system is unusable:
1. `tool_choice: any` on every Claude call — no prose routing ever
2. Pydantic validation on every LLM response
3. Retry with exponential backoff (max 3x) on all LLM calls
4. `tasks.json` persistence — pipeline survives worker crashes
5. RAM watchdog — prevents OOM on 20GB system
6. Checkpoint blocking — pipeline actually stops, not advisory

## Key Architectural Decisions Validated

- **Shared state via filesystem JSON** (not SQLite) — correct for single user
- **Task batching by model_key** — critical for performance; prevents per-task model swaps
- **Polling (not WebSockets)** for portal — correct for single user, 10s interval
- **Department isolation via system prompts** — each .txt file is the department's "brain"
- **Build order:** config → queue+Ollama → agents → pipeline → infra → portal

## Watch Out For

1. **`keep_alive=0` may need string `"0"` in some ollama-python versions** — verify in Phase 2
2. **WSL2 memory cap** — set `%UserProfile%\.wslconfig` with `memory=12GB` before Docker phase
3. **`host.docker.internal`** — requires `extra_hosts: [host.docker.internal:host-gateway]` in docker-compose
4. **pydantic-settings** — separate package; `from pydantic_settings import BaseSettings`
5. **Shallow QA tests** — system prompt must explicitly forbid trivial assertions
6. **`.gitattributes` with `eol=lf`** — prevent CRLF issues on Windows

## Phase Risk Summary

| Phase | Risk Level | Top concern |
|---|---|---|
| 1 — Foundation | Low | pydantic v2 import path |
| 2 — Queue + Ollama | Medium | Model unload / RAM verification |
| 3 — Agents | Medium | QA test depth; review always-approving |
| 4 — Pipeline | High | Task recovery; checkpoint bypass |
| 5 — Docker | Medium | WSL2 RAM + host.docker.internal |
| 6 — Finance + Portal | Low | WeasyPrint Docker-only |
| 7 — P2 | Low | Ambiguous routing loop limit |
