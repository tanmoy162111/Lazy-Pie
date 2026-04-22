# Issues: Solo AI Software Company
**Generated from:** `docs/prd-solo-ai-company.md`
**Date:** 2026-04-19
**Total Issues:** 19 | **Total Points:** 51

---

## Out of Scope (do not create issues for these)
- Multi-user / team collaboration
- External client-facing SaaS product
- Real-time pair programming sessions
- Mobile app generation
- Fine-tuning or training local models
- Payment collection / billing subscriptions

---

## Issue #1: Create monorepo folder structure and central config

**Type:** chore
**Priority:** P0
**Estimate:** 1 story point
**Labels:** infra, backend
**Depends on:** —
**Blocks:** #4, #5, #11, #13

### Description
Scaffold the entire monorepo directory tree as specified in the architecture, create the central `config/settings.py` driven by `.env`, and add `rate_card.json` and `.env.example`. This is the foundation every other issue builds on — nothing else can start without a valid project root.

### Acceptance Criteria
- [ ] Given the repo root, when `ls` is run, then all top-level directories exist: `orchestrator/`, `orchestrator/departments/`, `agents/prompts/`, `agents/codex/task_templates/`, `projects/`, `client-portal/`, `infra/`, `config/`, `.github/workflows/`.
- [ ] Given a valid `.env` file, when `python -c "from config.settings import settings; print(settings.CLAUDE_MODEL)"` is run, then it prints `claude-sonnet-4-6` without error.
- [ ] Given `.env.example`, when diffed against the schema in `config/settings.py`, then every required field has a corresponding example entry.

### Technical Notes
- Create `config/settings.py` using `pydantic-settings` `BaseSettings` — env-var driven, `.env` loaded via `Config.env_file`
- Required fields: `ANTHROPIC_API_KEY`, `OLLAMA_HOST`, `MODEL_QWEN`, `MODEL_PHI`, `MODEL_SMOLLM`, `RAM_PAUSE_THRESHOLD_GB=17.0`, `RAM_RESUME_THRESHOLD_GB=14.0`, `REDIS_URL`, `APPROVAL_WEBHOOK_SECRET`, `PROJECTS_DIR`, `COMPANY_NAME`, `OWNER_EMAIL`, `DEFAULT_HOURLY_RATE`, `CURRENCY`
- Create `config/rate_card.json` with default hourly rate 75 USD
- Create empty `__init__.py` files in every Python package directory
- Create `requirements.txt` with: `fastapi==0.111.0`, `uvicorn[standard]==0.30.0`, `celery==5.4.0`, `redis==5.0.7`, `anthropic==0.28.0`, `ollama==0.2.1`, `psutil==5.9.8`, `pydantic==2.7.3`, `pydantic-settings==2.3.0`, `python-dotenv==1.0.1`, `httpx==0.27.0`, `jinja2==3.1.4`, `weasyprint==62.3`, `gitpython==3.1.43`

### Test Requirements
- Unit tests required: yes — test `Settings` loads correctly from a mock `.env`
- Integration tests required: no
- E2E tests required: no

---

## Issue #2: Implement FastAPI app skeleton with /health endpoint

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #1
**Blocks:** #4

### Description
Create the FastAPI application entry point (`orchestrator/main.py`) with a working `/health` endpoint that returns system status, RAM usage, active Ollama model, and queue depth. This gives us a running server to build all other endpoints on top of and provides the first verifiable milestone.

### Acceptance Criteria
- [ ] Given the server is running, when `GET /health` is called, then it returns `{"status": "ok", "ram_gb": <float>, "active_model": <string|null>, "queue_depth": <int>}` with HTTP 200.
- [ ] Given `uvicorn orchestrator.main:app --reload` is run, when the process starts, then no import errors occur and the server is reachable at `localhost:8000`.
- [ ] Given RAM usage is read via `psutil`, when the response is compared against `psutil.virtual_memory().used`, then the `ram_gb` value is accurate within 0.1GB.

### Technical Notes
- `orchestrator/main.py`: FastAPI app, lifespan context manager, register all routers
- `/health` reads RAM via `psutil.virtual_memory()`, queue depth from Redis `LLEN` on the Celery default queue, active model from a module-level variable updated by the Ollama client
- Return `active_model: null` if no model is currently loaded
- Use `APIRouter` from the start — each department will add its own router

### Test Requirements
- Unit tests required: yes — mock `psutil` and Redis; assert response schema
- Integration tests required: no
- E2E tests required: no

---

## Issue #3: Implement Claude API wrapper with tool-use routing

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend, agent
**Depends on:** #1
**Blocks:** #6, #19

### Description
Build the Claude API wrapper (`orchestrator/claude_client.py`) and the `POST /chat` endpoint. Claude must respond exclusively via structured tool-use JSON calls — never free text — when routing tasks. This is the orchestration brain of the entire system; every project starts here.

### Acceptance Criteria
- [ ] Given a plain-English project brief, when `POST /chat` is called, then the Claude response contains at least one tool call (verifiable in `logs/`) and zero free-text routing decisions.
- [ ] Given a malformed or incomplete tool-call response from Claude, when Pydantic validation runs, then the request is rejected and re-sent to Claude with the validation error as context (max 2 retries).
- [ ] Given `ANTHROPIC_API_KEY` is missing from `.env`, when the server starts, then it raises a `ValueError` at startup (fail-fast, not at request time).

### Technical Notes
- Define tool schemas for all task types: `route_task(task_type, project_id, payload)`, `request_approval(checkpoint_name, project_id, context)`, `create_project(slug, title, type, brief_text)`
- `CLAUDE_CEO_SYSTEM` prompt: instruct Claude it is the CEO orchestrator, must use tool calls only, never prose routing, always state checkpoint name when blocking
- Wrap `_client.messages.create()` with Pydantic model validation on `response.content` — extract `tool_use` blocks only
- Log every Claude call to `projects/{slug}/logs/claude_{timestamp}.json`
- `POST /chat` body: `{"message": str, "project_id": str | null}`

### Test Requirements
- Unit tests required: yes — mock Anthropic SDK; assert tool-use extraction and Pydantic validation
- Integration tests required: yes — send a real brief to Claude and assert a `route_task` tool call is returned
- E2E tests required: no

---

## Issue #4: Implement Celery + Redis task queue with task schema

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend, infra
**Depends on:** #1, #2
**Blocks:** #6, #10

### Description
Build the async task queue (`orchestrator/task_queue.py`) using Celery with Redis as broker and result backend. Every agent action in the system is a Celery task — this is the nervous system that connects the Claude orchestrator to all department agents.

### Acceptance Criteria
- [ ] Given a task is enqueued via `enqueue_task(task_type, model_key, project_id, payload)`, when a Celery worker is running, then the task appears in `tasks.json` with status `queued` and transitions to `in_progress` then `complete`.
- [ ] Given a task fails, when the worker retries, then `tasks.json` shows `retries` incrementing up to 3 before status becomes `failed`.
- [ ] Given `GET /tasks`, when called, then it returns all tasks for all projects with their current status.

### Technical Notes
- `orchestrator/task_queue.py`: Celery app configured with Redis broker and result backend from `settings.REDIS_URL`
- Task schema matches `tasks.json` data model: `task_id` (UUID), `task_type`, `model_key`, `project_id`, `payload`, `status`, `retries`, `created_at`, `completed_at`
- Task state must be persisted to `projects/{project_id}/tasks.json` on every status change (queued → in_progress → complete/failed)
- Tasks are idempotent: re-enqueuing a `task_id` that already exists is a no-op
- Concurrency: `worker --concurrency=2` (RAM budget constraint)
- `POST /tasks/{id}/complete` endpoint for agent callbacks

### Test Requirements
- Unit tests required: yes — test task state transitions and idempotency
- Integration tests required: yes — enqueue a task, run worker, assert `tasks.json` updated correctly
- E2E tests required: no

---

## Issue #5: Implement Ollama client with dynamic model swap and RAM watchdog

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend, agent
**Depends on:** #1
**Blocks:** #7, #8, #9

### Description
Build the Ollama client (`orchestrator/ollama_client.py`) that manages local model loading, swapping, and inference. Includes the RAM watchdog that pauses the task queue above 17GB and resumes below 14GB. This is the execution layer for all three local department agents.

### Acceptance Criteria
- [ ] Given model A is loaded and model B is requested, when `swap_model(B)` is called, then Ollama logs confirm model A was unloaded before model B was loaded.
- [ ] Given RAM usage rises above 17GB, when the watchdog fires, then `GET /health` shows `queue_depth` frozen and no new tasks start until RAM drops below 14GB.
- [ ] Given `infer(model_key, system, user)` is called, when the model is not yet loaded, then it pulls and loads the model automatically before returning a response.
- [ ] Given any model pull fails (network error), when `infer` is called, then it falls back to `smollm3:3b` and logs the fallback event.

### Technical Notes
- `CURRENT_MODEL` module-level variable tracks the active model
- Swap: set `keep_alive=0` on current model to trigger Ollama unload, then `ollama.pull(target)` for new model
- RAM watchdog: background thread using `psutil`, checks every 5 seconds, sets a `threading.Event` that Celery workers check before dequeuing
- Model key → Ollama tag map: `{"qwen3": "qwen3:3b", "phi4mini": "phi4-mini", "smollm3": "smollm3:3b"}`
- Pull all 3 models at startup (Phase 1 verification step); fail fast if any pull fails

### Test Requirements
- Unit tests required: yes — mock `ollama` and `psutil`; test swap logic, watchdog thresholds, fallback
- Integration tests required: yes — call `infer` with a real Ollama instance; confirm response and model log
- E2E tests required: no

---

## Issue #6: Implement deterministic task router

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #3, #4
**Blocks:** #7, #8, #9, #10

### Description
Build the routing table (`orchestrator/router.py`) that maps every `task_type` to a `model_key` deterministically — no LLM inference involved. This is a pure lookup; it must never fail silently or fall through to an unexpected model.

### Acceptance Criteria
- [ ] Given any valid `task_type` string, when `route(task_type)` is called, then it returns the correct `model_key` matching the routing table with zero ambiguity.
- [ ] Given an unknown `task_type`, when `route()` is called, then it raises a `ValueError` immediately (never silently defaults to any model).
- [ ] Given the routing table, when compared against the `TaskType` enum, then every enum value has exactly one entry — no gaps, no duplicates.

### Technical Notes
- `TaskType` enum: `ORCHESTRATE`, `CODE_WRITE`, `CODE_REVIEW`, `PRD`, `QA`, `DEVOPS`, `PROPOSAL`, `CLIENT_COMMS`, `INVOICE`, `APPROVAL`
- Routing table: `ORCHESTRATE → claude`, `CODE_WRITE → qwen3`, `CODE_REVIEW → qwen3`, `PRD → phi4mini`, `QA → phi4mini`, `DEVOPS → phi4mini`, `PROPOSAL → smollm3`, `CLIENT_COMMS → smollm3`, `INVOICE → smollm3`, `APPROVAL → human`
- `route()` raises `ValueError` for unknown types — no fallthrough
- Export `TASK_TO_LLM` dict for use in Celery task dispatch

### Test Requirements
- Unit tests required: yes — test every enum value maps correctly; test unknown type raises ValueError
- Integration tests required: no
- E2E tests required: no

---

## Issue #7: Implement Engineering department — Qwen3 code writing and review

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend, agent
**Depends on:** #5, #6
**Blocks:** #12

### Description
Build the Engineering department (`orchestrator/departments/engineering.py`) that uses `qwen3:3b` for both code writing and code review. Qwen3 writes code from task specs derived from the PRD, then reviews its own output via a separate system prompt — no model swap needed between the two operations.

### Acceptance Criteria
- [ ] Given a feature spec (title, description, files_to_modify, acceptance_criteria), when the code-write task runs, then Python/JS files are created or modified and committed to the project's git repo.
- [ ] Given a completed code-write task, when the code-review task runs using the same `qwen3:3b` model, then a structured review is returned with fields: `issues[]`, `severity`, `approved: bool`.
- [ ] Given a review where `approved: false`, when the result is returned to the orchestrator, then the code-write task is re-enqueued automatically (max 3 retries before escalating to `failed`).

### Technical Notes
- `departments/engineering.py`: two functions — `write_code(spec, project_path)` and `review_code(diff, acceptance_criteria)`
- Code write system prompt: senior engineer persona, must follow existing code style, write tests alongside features, use conventional commit format
- Code review system prompt: strict reviewer, return JSON `{"issues": [...], "severity": "critical|warning|info", "approved": bool}`
- Use `gitpython` to stage and commit after successful review
- Store output in `tasks.json` `output` field as JSON string
- Task template files live in `agents/codex/task_templates/`

### Test Requirements
- Unit tests required: yes — mock Ollama; test write and review prompt construction and output parsing
- Integration tests required: yes — run write + review on a "hello world" FastAPI endpoint; assert file created and review returned
- E2E tests required: no

---

## Issue #8: Implement Product/QA/DevOps department — Phi-4-mini

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend, agent
**Depends on:** #5, #6
**Blocks:** #12

### Description
Build the Product, QA, and DevOps departments (`orchestrator/departments/product.py`, `qa.py`, `devops.py`) all backed by `phi4-mini`. Product writes the PRD from the confirmed brief. QA generates and runs a test suite. DevOps generates the Dockerfile and GitHub Actions CI/CD workflow for each project.

### Acceptance Criteria
- [ ] Given a confirmed `brief.json`, when the PRD task runs, then `projects/{slug}/PRD.md` is created containing problem statement, user stories, acceptance criteria, and time estimate.
- [ ] Given `PRD.md` and committed source code, when the QA task runs, then a test file is created alongside the source, `pytest` exits 0, and results are written to `tasks.json`.
- [ ] Given passing tests, when the DevOps task runs, then `projects/{slug}/Dockerfile` and `projects/{slug}/.github/workflows/ci.yml` are created with valid syntax (validated via `docker build --dry-run` equivalent and `yamllint`).

### Technical Notes
- `product.py`: system prompt loaded from `agents/prompts/product_prd.txt`; output is Markdown saved to `projects/{slug}/PRD.md`
- `qa.py`: system prompt from `agents/prompts/qa_testgen.txt`; must instruct phi4-mini to write pytest tests that exercise each acceptance criterion; run `pytest` as subprocess and capture output
- `devops.py`: system prompt from `agents/prompts/devops_dockerfile.txt`; generate Dockerfile (multi-stage) and `ci.yml` (pytest + ruff on PR)
- All system prompts stored as `.txt` files in `agents/prompts/` — not hardcoded in Python

### Test Requirements
- Unit tests required: yes — mock Ollama; test each department's prompt construction and file output
- Integration tests required: yes — run PRD generation on a sample brief; assert `PRD.md` contains required sections
- E2E tests required: no

---

## Issue #9: Implement Biz/Finance/Comms department — SmolLM3

**Type:** feature
**Priority:** P1
**Estimate:** 3 story points
**Labels:** backend, agent
**Depends on:** #5, #6
**Blocks:** #12, #15

### Description
Build the Business Development, Finance, and Client Operations departments (`orchestrator/departments/biz_dev.py`, `finance.py`, `client_ops.py`) backed by `smollm3:3b`. Covers proposal writing, client email drafting, and invoice data generation. These are lower-priority than core engineering but required for the full pipeline.

### Acceptance Criteria
- [ ] Given a project brief, when `POST /biz/proposal` is called, then a formatted Markdown proposal is returned with project description, scope, timeline, and pricing.
- [ ] Given project scope and `rate_card.json`, when `POST /finance/invoice` is called, then invoice data is returned as structured JSON with fields: `project_name`, `line_items[]`, `total`, `currency`, `owner_details`.
- [ ] Given a pipeline stage update, when `POST /client/comms` is called, then a professional plain-English status update is returned suitable for sending to a client.

### Technical Notes
- System prompts loaded from: `agents/prompts/biz_proposal.txt`, `agents/prompts/finance_invoice.txt`
- Finance task returns JSON (not Markdown) — this feeds directly into the PDF generation in #15
- `biz_dev.py`: `write_proposal(brief, rate_card)` — returns Markdown string
- `finance.py`: `generate_invoice_data(project, time_logs, rate_card)` — returns dict
- `client_ops.py`: `draft_status_update(project_slug, stage, notes)` — returns plain-text string
- SmolLM3 is also the fallback for qwen3 and phi4-mini failures — implement `get_model_with_fallback(model_key)` utility here

### Test Requirements
- Unit tests required: yes — mock Ollama; test each function's output schema
- Integration tests required: yes — call `generate_invoice_data` and assert all required fields present
- E2E tests required: no

---

## Issue #10: Implement approval system with checkpoint blocking

**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend
**Depends on:** #4, #6
**Blocks:** #12, #16, #19

### Description
Build the checkpoint approval system (`orchestrator/approval.py`) with `GET /approvals` and `POST /approvals/respond` endpoints. The pipeline must block at all 3 checkpoints (brief confirmation, deploy approval, invoice approval) until the owner responds. This is the only mechanism for human control over the autonomous pipeline.

### Acceptance Criteria
- [ ] Given a checkpoint is reached, when the pipeline attempts to advance, then it blocks until `POST /approvals/respond` is called with the matching `approval_id`.
- [ ] Given `POST /approvals/respond` with `approved: false`, when the pipeline receives it, then the current project's status is set to `halted` and no further tasks are enqueued.
- [ ] Given `GET /approvals`, when called, then it returns all pending approvals with fields: `approval_id`, `checkpoint_name`, `project_id`, `context`, `created_at`.
- [ ] Given the `APPROVAL_WEBHOOK_SECRET` header is missing or wrong, when `POST /approvals/respond` is called, then it returns HTTP 401.

### Technical Notes
- `approval.py`: in-memory dict `PENDING_APPROVALS` keyed by UUID; persist to `projects/{slug}/logs/approvals.json`
- Pipeline blocking: Celery task polls `PENDING_APPROVALS` with 5s sleep loop; timeout after 24 hours marks approval as `expired`
- Webhook secret validation: compare `X-Approval-Secret` header against `settings.APPROVAL_WEBHOOK_SECRET` using `hmac.compare_digest`
- 3 named checkpoints: `"brief_confirmed"`, `"deploy_approved"`, `"invoice_approved"`
- Notification: log to console + write to `projects/{slug}/logs/approvals.json` (email/webhook deferred to open question)

### Test Requirements
- Unit tests required: yes — test blocking logic, secret validation, approved/rejected state transitions
- Integration tests required: yes — simulate full checkpoint cycle via API calls
- E2E tests required: no

---

## Issue #11: Implement project state persistence

**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #1
**Blocks:** #12, #15, #16

### Description
Build the project state management layer that creates and maintains `brief.json`, `PRD.md`, `tasks.json`, `logs/`, and `invoices/` for every project. All agents read from and write to this shared state — it is the single source of truth for project progress.

### Acceptance Criteria
- [ ] Given a new project brief via `POST /chat`, when the brief is confirmed, then `projects/{slug}/` is created with `brief.json` populated and `status: "briefing"`.
- [ ] Given any task status change, when the Celery worker updates it, then `tasks.json` reflects the new status within 1 second.
- [ ] Given `GET /tasks`, when called with a `project_id` filter, then only tasks belonging to that project are returned.

### Technical Notes
- `project_store.py` (new file in `orchestrator/`): functions `create_project`, `get_project`, `update_project_status`, `add_task`, `update_task_status`
- Slugs: lowercase, hyphens, derived from project title (e.g. "My API" → "my-api")
- All file I/O uses `pathlib.Path` — no raw string concatenation for paths
- `brief.json` schema matches PRD Section 8 exactly
- `tasks.json` is an append-only list; never delete entries, only update `status`

### Test Requirements
- Unit tests required: yes — test `create_project` creates correct directory structure; test `update_task_status` idempotency
- Integration tests required: no
- E2E tests required: no

---

## Issue #12: Implement end-to-end pipeline orchestration

**Type:** feature
**Priority:** P0
**Estimate:** 5 story points
**Labels:** backend, agent
**Depends on:** #7, #8, #9, #10, #11
**Blocks:** #17, #18

### Description
Wire all departments into a single autonomous pipeline that runs from brief confirmation to deployment. Claude (via tool calls) sequences tasks, monitors progress, handles retries, and surfaces the 3 checkpoints. This is the capstone of the entire system — when this works, the company runs.

### Acceptance Criteria
- [ ] Given a project brief sent via `POST /chat`, when all 3 checkpoints are approved, then source code, tests, Dockerfile, and CI workflow are committed to the project's git repo without any manual intervention between checkpoints.
- [ ] Given a code task fails 3 times, when the retry limit is hit, then the pipeline halts and creates a `failed` approval item visible in `GET /approvals`.
- [ ] Given a "hello world" FastAPI project brief, when the pipeline completes, then `pytest` passes on the generated code and `GET /health` shows `queue_depth: 0`.
- [ ] Given task batching by `model_key`, when the pipeline runs, then Ollama logs show at most 2 model swaps per project (Qwen3 batch → Phi4-mini batch → SmolLM3 batch).

### Technical Notes
- `orchestrator/pipeline.py` (new file): `run_pipeline(project_id)` — the main orchestration function called by Celery after brief confirmation
- Pipeline stages: `brief → [CHECKPOINT 1] → prd → code_write → code_review → qa → devops → [CHECKPOINT 2] → deploy → invoice → [CHECKPOINT 3]`
- Task batching: group all `qwen3` tasks first, then `phi4mini`, then `smollm3` — pass to queue as ordered batches
- Retry loop for code: if QA fails, re-enqueue `code_write` + `code_review` (max 3 rounds)
- All pipeline events logged to `projects/{slug}/logs/pipeline_{timestamp}.json`
- `POST /chat` response includes `pipeline_status` field showing current stage

### Test Requirements
- Unit tests required: yes — test stage sequencing, retry logic, checkpoint insertion
- Integration tests required: yes — run full pipeline on a "hello world" project with mocked LLM responses
- E2E tests required: yes — run full pipeline with real Ollama and Claude; assert passing tests and committed code

---

## Issue #13: Create Docker Compose stack, Dockerfiles, and nginx config

**Type:** chore
**Priority:** P0
**Estimate:** 3 story points
**Labels:** infra
**Depends on:** #1
**Blocks:** #14

### Description
Create the full infrastructure stack: `Dockerfile.orchestrator`, `Dockerfile.portal`, `docker-compose.yml` with all 5 services (redis, orchestrator, worker, portal, nginx), and `nginx.conf` routing traffic to the right containers. When this is done, the entire system starts with a single `docker compose up -d`.

### Acceptance Criteria
- [ ] Given `docker compose -f infra/docker-compose.yml up -d`, when all containers start, then `docker compose ps` shows all 5 services as `running`.
- [ ] Given nginx is running, when `curl http://localhost/health` is called, then it proxies to the orchestrator and returns HTTP 200.
- [ ] Given nginx is running, when `curl http://localhost:3000` is called, then the Next.js portal homepage loads.
- [ ] Given the orchestrator container starts, when it cannot reach `host.docker.internal:11434` (Ollama), then it starts anyway and logs a warning rather than crashing.

### Technical Notes
- `Dockerfile.orchestrator`: Python 3.11-slim base, install WeasyPrint system deps (`libpango`, `libharfbuzz`, `libpangoft2`), pip install requirements
- `Dockerfile.portal`: Node 20-alpine base, `next build`, serve with `next start`
- `docker-compose.yml`: services = redis, orchestrator, worker (same image, different command), portal, nginx; volumes for `./projects:/app/projects` and Docker socket
- `nginx.conf`: proxy `/` to portal `:3000`, proxy `/api` to orchestrator `:8000`
- Ollama runs natively on Windows host — containers reach it via `host.docker.internal:11434`

### Test Requirements
- Unit tests required: no
- Integration tests required: yes — `docker compose up` and verify all 5 services healthy
- E2E tests required: no

---

## Issue #14: Create GitHub Actions CI and approval-gated deploy workflows

**Type:** chore
**Priority:** P0
**Estimate:** 2 story points
**Labels:** infra
**Depends on:** #13
**Blocks:** —

### Description
Create `.github/workflows/ci.yml` (run pytest + ruff on every PR) and `.github/workflows/deploy.yml` (build and deploy on main merge, gated by GitHub environment approval). These are the CI/CD workflows for the orchestrator system itself — separate from the per-project CI files generated by the DevOps agent.

### Acceptance Criteria
- [ ] Given a PR is opened against `main`, when the CI workflow runs, then `pytest --tb=short -q` and `ruff check .` both pass green.
- [ ] Given a merge to `main`, when the deploy workflow triggers, then it requires manual approval in the GitHub `production` environment before deploying.
- [ ] Given the deploy is approved, when the SSH deploy step runs, then `docker compose up -d --build` is executed on the target host.

### Technical Notes
- `ci.yml`: triggers on `pull_request` to `main`; jobs: `test` (pytest) and `lint` (ruff)
- `deploy.yml`: triggers on `push` to `main`; single `deploy` job with `environment: production` (manual approval gate in GitHub settings)
- Deploy step uses `appleboy/ssh-action@v1` with secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_KEY`
- Add `pytest` and `ruff` to `requirements.txt` dev dependencies

### Test Requirements
- Unit tests required: no
- Integration tests required: no
- E2E tests required: yes — open a test PR and confirm CI workflow runs and passes

---

## Issue #15: Implement PDF invoice generation with Jinja2 and WeasyPrint

**Type:** feature
**Priority:** P1
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #9, #11
**Blocks:** —

### Description
Build the invoice PDF generator that takes structured invoice data from the Finance agent and renders it to a styled PDF using a Jinja2 HTML template and WeasyPrint. The PDF is saved to `projects/{slug}/invoices/` and returned as a file download from `POST /finance/invoice`.

### Acceptance Criteria
- [ ] Given valid invoice data JSON from the Finance agent, when `POST /finance/invoice` is called, then a PDF file is saved to `projects/{slug}/invoices/invoice_{timestamp}.pdf` and returned with `Content-Type: application/pdf`.
- [ ] Given the PDF, when opened, then it contains: company name, project name, line items table, subtotal, total, currency, and owner email — all populated from `rate_card.json` and invoice data.
- [ ] Given WeasyPrint is running inside Docker (Linux environment), when PDF generation runs, then no system library errors occur.

### Technical Notes
- Jinja2 template at `agents/prompts/invoice_template.html` — simple, printable HTML layout
- `finance.py`: add `render_invoice_pdf(invoice_data, output_path)` function
- WeasyPrint must run in the Docker container (Linux libs available); do not run natively on Windows host
- Return PDF via `fastapi.responses.FileResponse`
- Save path: `settings.PROJECTS_DIR / slug / "invoices" / f"invoice_{timestamp}.pdf"`

### Test Requirements
- Unit tests required: yes — test Jinja2 template renders without errors given valid data
- Integration tests required: yes — generate a real PDF inside Docker and assert file size > 0
- E2E tests required: no

---

## Issue #16: Build Next.js client portal with project status and approvals view

**Type:** feature
**Priority:** P1
**Estimate:** 5 story points
**Labels:** frontend
**Depends on:** #10, #11
**Blocks:** #17

### Description
Build the Next.js 14 TypeScript client portal that shows the owner all active projects, their current pipeline stage, and any pending approval checkpoints. This is the owner's dashboard — the single place to monitor autonomous work and respond to checkpoints without using the terminal.

### Acceptance Criteria
- [ ] Given the portal is running, when `localhost:3000/projects/{slug}` is visited, then the page displays: project title, current status, pipeline stage progress bar, and any pending approvals.
- [ ] Given a pending approval, when the owner clicks Approve or Reject on the portal, then `POST /approvals/respond` is called and the approval is removed from the pending list within 2 seconds.
- [ ] Given `localhost:3000`, when the homepage is visited, then all projects are listed with their status and a link to each project detail page.

### Technical Notes
- Pages: `pages/index.tsx` (project list), `pages/projects/[slug].tsx` (project detail)
- Components: `ProjectCard`, `PipelineProgress`, `ApprovalCard`
- Data fetching: `getServerSideProps` polling `/health` and `/tasks?project_id={slug}` every 10s
- Approval action: calls `POST /api/approvals/respond` — Next.js API route proxies to orchestrator
- Minimal styling — functional over decorative; Tailwind CSS if available, otherwise inline styles
- No auth required for MVP (single-owner, runs locally)

### Test Requirements
- Unit tests required: yes — test `ProjectCard` and `ApprovalCard` render correctly with mock data
- Integration tests required: no
- E2E tests required: yes — visit portal, confirm project list renders; click approve on a mock approval and assert API called

---

## Issue #17: Add project brief submission form to portal

**Type:** feature
**Priority:** P2
**Estimate:** 2 story points
**Labels:** frontend
**Depends on:** #16, #12
**Blocks:** —

### Description
Add a brief submission form to the Next.js portal so the owner can start a new project from the browser without using the terminal or a separate API client. The form posts to `POST /chat` and redirects to the new project's status page.

### Acceptance Criteria
- [ ] Given the portal homepage, when the "New Project" button is clicked, then a form appears with fields: title, project type (dropdown), and brief text (textarea).
- [ ] Given a completed form, when submitted, then `POST /chat` is called with the brief and the owner is redirected to `localhost:3000/projects/{slug}`.
- [ ] Given an empty brief field, when the form is submitted, then a validation error is shown inline and no API call is made.

### Technical Notes
- Add `NewProjectForm` component to `pages/index.tsx`
- Project type dropdown values: `web_app`, `api`, `cli`, `saas`
- On successful submission, extract `project_id` from response and redirect
- Use React `useState` for form state — no external form library needed

### Test Requirements
- Unit tests required: yes — test form validation (empty brief blocked)
- Integration tests required: no
- E2E tests required: no

---

## Issue #18: Add per-project API cost tracking

**Type:** feature
**Priority:** P2
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #12
**Blocks:** —

### Description
Track the number of Claude API calls and estimated cost per project. Log this to `projects/{slug}/logs/cost.json` and surface it in `GET /health` and the portal project detail page.

### Acceptance Criteria
- [ ] Given a Claude API call is made, when the response is received, then `input_tokens`, `output_tokens`, and estimated cost (at current Sonnet 4.6 rates) are appended to `projects/{slug}/logs/cost.json`.
- [ ] Given `GET /health`, when called, then the response includes `total_api_cost_usd` summed across all projects in the current session.
- [ ] Given the portal project detail page, when viewed, then it shows total Claude API calls and estimated cost for that project.

### Technical Notes
- Wrap `claude_client.py` `ask_claude()` to extract `usage.input_tokens` and `usage.output_tokens` from the response
- Cost calculation: Sonnet 4.6 pricing — input $3/M tokens, output $15/M tokens (update if rates change)
- `cost.json`: array of `{"timestamp", "input_tokens", "output_tokens", "cost_usd", "task_type"}`
- Add `cost_usd` field to portal project detail page

### Test Requirements
- Unit tests required: yes — test cost calculation function with known token counts
- Integration tests required: no
- E2E tests required: no

---

## Issue #19: Implement ambiguous task routing with owner confirmation

**Type:** feature
**Priority:** P2
**Estimate:** 2 story points
**Labels:** backend, agent
**Depends on:** #3, #10
**Blocks:** —

### Description
When Claude cannot confidently classify an owner message into a known `task_type`, surface the ambiguity to the owner with a suggested routing rather than silently misrouting. This prevents lost work from misdirected tasks.

### Acceptance Criteria
- [ ] Given a message that Claude classifies with confidence below a defined threshold, when `POST /chat` is called, then the response includes `{"ambiguous": true, "suggested_department": "...", "reason": "..."}` and no task is enqueued.
- [ ] Given the owner confirms the suggested routing via `POST /approvals/respond`, when approved, then the task is enqueued to the suggested department.
- [ ] Given the owner rejects the suggested routing, when rejected with a note, then Claude re-classifies using the note as additional context.

### Technical Notes
- Add `route_ambiguous(message, suggested_department, confidence_score, reason)` tool to Claude tool schema
- Confidence threshold: if Claude calls `route_ambiguous` instead of `route_task`, treat as ambiguous
- Reuse approval system from #10 with checkpoint name `"routing_confirmation"`
- Log ambiguous routing events to `projects/{slug}/logs/routing.json`

### Test Requirements
- Unit tests required: yes — test ambiguous tool-call detection and approval creation
- Integration tests required: no
- E2E tests required: no

---

## Dependency Graph

```
Phase 1 — Foundation (Day 1)
  #1 (monorepo + config)
  #2 (FastAPI + /health)          → needs #1
  #3 (Claude tool-use routing)    → needs #1

Phase 2 — Task Queue & Ollama (Day 1-2)
  #4 (Celery + Redis queue)       → needs #1, #2
  #5 (Ollama client + watchdog)   → needs #1
  #6 (deterministic router)       → needs #3, #4

Phase 3 — Agent Departments (Day 2-3)
  #7 (Engineering: Qwen3)         → needs #5, #6
  #8 (Product/QA/DevOps: Phi4)    → needs #5, #6
  #9 (Biz/Finance: SmolLM3)       → needs #5, #6

Phase 4 — Pipeline & Checkpoints (Day 3-4)
  #10 (approval system)           → needs #4, #6
  #11 (project state persistence) → needs #1
  #12 (end-to-end pipeline)       → needs #7, #8, #9, #10, #11

Phase 5 — Infrastructure (Day 4-5)
  #13 (Docker Compose + nginx)    → needs #1
  #14 (GitHub Actions CI/CD)      → needs #13

Phase 6 — Finance & Portal (Day 5-6)
  #15 (PDF invoice generation)    → needs #9, #11
  #16 (Next.js portal)            → needs #10, #11

Phase 7 — P2 Features (Day 6-7)
  #17 (brief submission form)     → needs #16, #12
  #18 (cost tracking)             → needs #12
  #19 (ambiguous routing)         → needs #3, #10
```

---

## Summary

| Metric | Value |
|---|---|
| Total issues | 19 |
| P0 issues (blockers) | 14 |
| P1 issues | 2 |
| P2 issues | 3 |
| Total phases | 7 |
| Total estimated points | 51 |
| Issues pushed to GitHub | 0 / 19 (pending confirmation) |
