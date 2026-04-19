# Pitfalls Research: Solo AI Software Company

## Critical Pitfalls (will break the system)

### 1. Free-text Claude routing
**Warning sign:** Claude response has no `tool_use` blocks; `content[0].type == "text"`
**Prevention:** Always set `tool_choice={"type": "any"}` — this forces a tool call every time, no prose fallback
**Phase:** Phase 1 (Claude client) — validate in first integration test

### 2. Celery task state lost on worker crash
**Warning sign:** Worker restarts and tasks disappear from queue; `tasks.json` shows `in_progress` indefinitely
**Prevention:** Set `task_acks_late=True` in Celery config — task stays in queue until acknowledged on success
**Phase:** Phase 2 (task queue)

### 3. Ollama model not unloading (RAM never freed)
**Warning sign:** RAM stays high after model swap; `GET /health` shows previous model still as `active_model`
**Prevention:** After `keep_alive=0` call, poll `ollama.list()` to confirm model is gone before loading next; add 2s sleep if needed
**Phase:** Phase 2 (Ollama client) — verify with real Ollama during Phase 2 integration test

### 4. Pydantic v1 vs v2 incompatibility
**Warning sign:** `ImportError: cannot import name 'BaseSettings' from 'pydantic'`
**Prevention:** Install `pydantic-settings` separately; use `from pydantic_settings import BaseSettings` (not `from pydantic`)
**Phase:** Phase 1 (config) — catches immediately at startup

### 5. WSL2 memory not released back to Windows
**Warning sign:** Docker Desktop memory usage grows and never shrinks; Windows Task Manager shows WSL2 consuming all RAM
**Prevention:** Create `%UserProfile%\.wslconfig` with `[wsl2]\nmemory=12GB\nswap=4GB` — caps WSL2 to leave headroom for Ollama on host
**Phase:** Before Phase 5 (Docker) — configure before running Docker stack

### 6. host.docker.internal unreachable inside container
**Warning sign:** `ConnectionRefusedError: [Errno 111] Connection refused` when container tries to reach Ollama on host
**Prevention:** Add `extra_hosts: ["host.docker.internal:host-gateway"]` to orchestrator and worker services in docker-compose.yml; set `OLLAMA_HOST=http://host.docker.internal:11434`
**Phase:** Phase 5 (Docker Compose)

## Moderate Pitfalls (degrade quality silently)

### 7. Shallow generated tests (assert True / assert response is not None)
**Warning sign:** pytest passes 100% but code has obvious bugs; tests don't exercise acceptance criteria
**Prevention:** QA system prompt must explicitly require: "Write tests that would fail if the feature does not work. Each test must exercise one acceptance criterion from the PRD. Never write trivial assertions."
**Phase:** Phase 3 (QA department agent)

### 8. Code review that always returns approved: true
**Warning sign:** Review output always has `"approved": true` regardless of code quality
**Prevention:** Review system prompt must include: "If you find any issue, set approved to false and list specific line numbers. Never approve code with syntax errors, undefined variables, or missing imports."
**Phase:** Phase 3 (Engineering department agent)

### 9. Task batching not implemented — slow cold swaps
**Warning sign:** Pipeline takes 3x longer than expected; Ollama logs show frequent model swaps between individual tasks
**Prevention:** In `pipeline.py`, group tasks by model_key before enqueuing: all qwen3 tasks first, then phi4mini, then smollm3
**Phase:** Phase 4 (pipeline orchestration)

### 10. Invoice Jinja2 template rendering HTML entities
**Warning sign:** PDF contains `&amp;` instead of `&`, `&lt;` instead of `<`
**Prevention:** Use `{{ value | safe }}` for known-safe values, or ensure values are plain strings not HTML; test PDF with a project containing special characters
**Phase:** Phase 6 (PDF invoice)

### 11. Next.js polling hammering the FastAPI server
**Warning sign:** FastAPI logs show hundreds of /health and /tasks requests per minute; Redis queue fills with phantom tasks
**Prevention:** Use `useEffect` with `setInterval(fetch, 10000)` — 10s interval, not 1s; cancel interval in cleanup function; only poll on project detail page, not homepage
**Phase:** Phase 6 (portal)

## Windows / Docker-Specific Pitfalls

### 12. Volume mount path separators on Windows
**Warning sign:** `Error: ENOENT: no such file or directory, open '/app/projects/...'` inside container
**Prevention:** In docker-compose.yml use forward slashes: `./projects:/app/projects` — Docker Compose handles Windows path conversion automatically when using WSL2 backend
**Phase:** Phase 5 (Docker)

### 13. WeasyPrint import error on Windows host
**Warning sign:** `OSError: cannot load library 'pango-1.0-0'` when running outside Docker
**Prevention:** Never import WeasyPrint in code paths that run on the Windows host; only call it from within the Docker container; wrap in try/except with clear error message
**Phase:** Phase 6 (invoice generation)

### 14. Git line ending issues (CRLF vs LF)
**Warning sign:** `ruff check` fails with CRLF warnings; generated code files have `\r\n` endings
**Prevention:** Add `.gitattributes` with `* text=auto eol=lf` at repo root; set `git config core.autocrlf false` in the repo
**Phase:** Phase 1 (repo setup)

### 15. Docker Desktop WSL2 backend not enabled
**Warning sign:** `docker: Error response from daemon: ... WSL 2 installation is incomplete`
**Prevention:** Document in README: Docker Desktop → Settings → General → "Use WSL 2 based engine" must be checked; require WSL2 Ubuntu distro installed
**Phase:** Phase 5 (Docker)

## Security Pitfalls

### 16. API keys in docker-compose.yml
**Warning sign:** `ANTHROPIC_API_KEY=sk-ant-...` hardcoded in docker-compose.yml or Dockerfile
**Prevention:** Always use `env_file: .env` in docker-compose.yml; add `.env` to `.gitignore`; document `.env.example` only
**Phase:** Phase 1 (repo setup) and Phase 5 (Docker)

### 17. Approval webhook without secret validation
**Warning sign:** `POST /approvals/respond` accepts any request; anyone who knows the URL can approve deployments
**Prevention:** Validate `X-Approval-Secret` header using `hmac.compare_digest()` (not `==`) on every approval request; return 401 on mismatch
**Phase:** Phase 4 (approval system)

### 18. Logging secrets in task payloads
**Warning sign:** `logs/claude_*.json` contains `ANTHROPIC_API_KEY` values in logged request payloads
**Prevention:** Never log the full request object; log only `task_type`, `project_id`, `token_count`, `status` — scrub payload before logging
**Phase:** Phase 1-2 (logging setup)

## Phase-by-Phase Risk Map

| Phase | Top Risk | Mitigation |
|---|---|---|
| 1 — Foundation | pydantic-settings import error | Test settings load at startup; fail fast |
| 2 — Task queue + Ollama | Model not unloading; RAM not freed | Integration test: load model, unload, verify RSS drops |
| 3 — Department agents | Shallow tests; always-approved reviews | Adversarial test: submit broken code; verify review rejects |
| 4 — Pipeline | Task state loss on crash; checkpoint bypass | Test: kill worker mid-task; verify recovery |
| 5 — Docker | WSL2 RAM; host.docker.internal | Test: `curl http://host.docker.internal:11434` from inside container |
| 6 — Finance + Portal | WeasyPrint on host; polling rate | Test PDF inside Docker only; verify 10s interval in browser |
| 7 — P2 features | Ambiguous routing loop | Max 2 re-classification attempts then escalate to owner |
