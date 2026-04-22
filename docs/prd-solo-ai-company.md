# PRD: Solo AI Software Company
**Status:** Draft
**Author:** TBD
**Date:** 2026-04-19
**Version:** 1.1

---

## 1. Problem Statement
A solo developer wants to build software projects without doing the manual work of scoping, coding, testing, and deploying themselves. Today, going from an idea to production-ready software requires context-switching across many tools, writing boilerplate, managing test suites, and handling DevOps — all of which is time-consuming for a single person. This system eliminates that friction by providing a fully autonomous AI software factory: the owner describes an idea in natural language, and specialised AI agents handle every downstream step (PRD, architecture, code, review, QA, deployment, invoicing) with minimal human intervention beyond three explicit approval checkpoints.

---

## 2. Goals
- The owner can describe any software idea in plain English and receive a deployable codebase without writing code manually.
- The pipeline completes a standard feature (PRD → code → tests → deploy) in under 10 minutes of wall-clock time for a well-scoped brief.
- Each department agent produces output that the next agent can consume without manual reformatting or correction.
- The system runs entirely on local hardware (Windows 11, 20GB RAM) with no cloud compute costs beyond Claude API calls.
- The owner is interrupted only at the 3 defined checkpoints (brief confirmation, deploy approval, invoice approval).

---

## 3. Non-Goals (Out of Scope)
- Multi-user or team collaboration — this is a single-owner system only.
- External client-facing SaaS — the client portal is for the owner's own project tracking, not a product to sell.
- Real-time pair programming or interactive coding sessions — agents run autonomously, not interactively.
- Mobile app generation — scope is limited to web apps, APIs, and CLI tools.
- Fine-tuning or training local models — Ollama models are used as-is.
- Billing, subscriptions, or payment processing for the owner's own clients — invoice generation produces a PDF only; payment collection is out of scope.

---

## 4. User Stories

**Must Have (P0)**
- As the owner, I want to send a plain-English project brief via chat so that the system automatically generates a PRD without me writing it.
- As the owner, I want Gemma 4 to write working code from the PRD so that I receive a committed codebase without coding manually.
- As the owner, I want Qwen2.5-Coder to review the generated code so that bugs and style issues are caught before QA.
- As the owner, I want Gemma 4 to generate and run a test suite so that I know the code meets the acceptance criteria before deployment.
- As the owner, I want to approve or reject each checkpoint via a single API call so that I stay in control of the pipeline without manual intervention elsewhere.
- As the owner, I want the orchestrator to use structured tool-call JSON (not free text) when routing tasks so that agent handoffs are deterministic and never silently fail.

**Should Have (P1)**
- As the owner, I want Llama3.1:8b to draft a project proposal or client-facing email so that I can communicate project status without writing copy.
- As the owner, I want Llama3.1:8b to generate a PDF invoice from project data so that I can bill for completed work immediately after deployment approval.
- As the owner, I want to view all active projects and their pipeline stage in the Next.js portal so that I can monitor progress at a glance.
- As the owner, I want the RAM watchdog to pause the task queue automatically when usage exceeds 17GB so that my system never thrashes or crashes.
- As the owner, I want Gemma 4 to generate Dockerfiles and GitHub Actions workflows so that every project ships with a working CI/CD pipeline.

**Nice to Have (P2)**
- As the owner, I want a brief submission form on the client portal so that I can start a project from a browser tab instead of a terminal.
- As the owner, I want per-project cost tracking (API call counts, estimated cost) so that I can see what each project costs to build.
- As the owner, I want the orchestrator to suggest which department to route an ambiguous task to, and ask me to confirm, so that routing errors are surfaced rather than silently misdirected.

---

## 5. Functional Requirements

1. The system shall expose a `POST /chat` endpoint that accepts a plain-English message and routes it through Claude API using structured tool-use calls (not free-text parsing).
2. The system shall maintain a task queue (Celery + Redis) where each task carries: `task_id`, `task_type`, `model_key`, `project_id`, `payload`, `status`.
3. The system shall route tasks to the correct model based on `task_type` using a deterministic routing table (not LLM inference).
4. The system shall load and unload Ollama models dynamically; only one model may be loaded at a time; tasks must be batched by `model_key` to minimise cold-swap frequency.
5. The system shall pause the task queue when total process RSS exceeds 17GB and resume automatically when RSS drops below 14GB.
6. The system shall expose `GET /approvals` and `POST /approvals/respond` endpoints; the pipeline shall block at each of the 3 checkpoints until a response is received.
7. The system shall persist each project's state as structured files: `projects/{slug}/brief.json`, `PRD.md`, `tasks.json`, `logs/`, `invoices/`.
8. The system shall generate test files alongside every code commit; no code shall be marked complete without a corresponding test.
9. The system shall generate a Dockerfile and CI workflow (GitHub Actions) for every project at the DevOps stage.
10. The system shall generate a PDF invoice using a Jinja2 template and WeasyPrint; the invoice must include project name, line items, total, and owner details from `rate_card.json`.
11. The Next.js client portal shall display project status, current pipeline stage, and pending approvals at `localhost:3000/projects/{slug}`.
12. The orchestrator shall expose `GET /health` returning system status, RAM usage (GB), active model, and queue depth.

---

## 6. Non-Functional Requirements
- **Performance:** Each local LLM inference call (PRD, code, review, test) shall complete within 3 minutes on the target hardware. Pipeline stage transitions shall add no more than 5 seconds of overhead.
- **Security:** All secrets (API keys, webhook secret) shall be loaded from `.env` only; never hardcoded. The approval webhook endpoint shall validate `APPROVAL_WEBHOOK_SECRET` on every request.
- **Reliability:** If an Ollama inference call fails, the task shall be retried up to 3 times with exponential backoff before being marked failed and surfaced to the owner via `GET /approvals`.
- **Scalability:** The system is designed for a single concurrent user; no horizontal scaling is required. Task concurrency is limited to 2 Celery workers to stay within RAM budget.
- **Portability:** All services (orchestrator, worker, portal, redis) shall run via Docker Compose so the entire stack is portable and reproducible.

---

## 7. Technical Approach
- **Backend:** Python 3.11, FastAPI (orchestrator API), Celery (async task queue), Redis (broker + result backend).
- **Frontend:** Next.js 14 (TypeScript), served at port 3000, reverse-proxied by nginx.
- **Local inference:** Ollama (native Windows installer), models loaded on demand. One model slot at a time.
- **Cloud inference:** Anthropic SDK (`anthropic` Python package), Sonnet 4.6, tool-use mode for all routing decisions.
- **Infrastructure:** Docker Desktop (Windows) + WSL2 backend, Docker Compose stack, GitHub Actions CI/CD.
- **PDF generation:** Jinja2 templates + WeasyPrint.
- **Agents involved:** CEO/Orchestrator (Claude), Engineer+Reviewer (Qwen3), PRD+QA+DevOps (Phi-4-mini), Comms+Finance (SmolLM3).
- **Models:**
  - `claude-sonnet-4-6` — orchestration and checkpoint reasoning (cloud, minimal calls)
  - `qwen3:3b` — code writing and code review (~2GB RAM, ~25 tok/s on CPU)
  - `phi4-mini` — PRD writing, test generation, Dockerfile, CI scripts (~2.5GB RAM)
  - `smollm3:3b` — proposals, client comms, invoice drafts (~2GB RAM)
  - Fallback for all local slots: `smollm3:3b`

---

## 8. Data Model Changes

**New: `projects/{slug}/brief.json`**
```json
{
  "project_id": "string",
  "slug": "string",
  "title": "string",
  "type": "web_app | api | cli | saas",
  "brief_text": "string",
  "confirmed_at": "ISO8601 | null",
  "status": "briefing | scoping | building | testing | deploying | invoicing | complete"
}
```

**New: `projects/{slug}/tasks.json`**
```json
[{
  "task_id": "string",
  "task_type": "prd | code_write | code_review | qa | devops | proposal | invoice",
  "model_key": "qwen3 | phi4mini | smollm3 | claude",
  "status": "queued | in_progress | complete | failed",
  "input": "string",
  "output": "string | null",
  "retries": 0,
  "created_at": "ISO8601",
  "completed_at": "ISO8601 | null"
}]
```

**New: `config/rate_card.json`**
```json
{
  "hourly_rate": 75,
  "currency": "USD",
  "project_types": { "web_app": 120, "api": 80, "cli": 60 }
}
```

---

## 9. API Changes

**New endpoints:**

| Method | Path | Description |
|---|---|---|
| `POST` | `/chat` | Accept owner message; Claude routes to task queue |
| `GET` | `/approvals` | List all pending checkpoint approvals |
| `POST` | `/approvals/respond` | Approve or reject a checkpoint |
| `POST` | `/tasks/prd` | Trigger PRD generation for a project |
| `POST` | `/tasks/code` | Enqueue a code-writing task (async) |
| `POST` | `/tasks/review` | Enqueue a code review task |
| `POST` | `/tasks/qa` | Enqueue test generation + execution |
| `POST` | `/tasks/devops` | Generate Dockerfile + CI workflow |
| `POST` | `/biz/proposal` | Draft a proposal via Llama3.1:8b |
| `POST` | `/finance/invoice` | Generate PDF invoice |
| `POST` | `/client/comms` | Draft client-facing communication |
| `GET` | `/health` | System status, RAM, active model, queue depth |
| `GET` | `/tasks` | List all tasks with status |
| `POST` | `/tasks/{id}/complete` | Agent callback on task completion |

---

## 10. Acceptance Criteria
- [ ] `POST /chat` with a plain-English brief returns a Claude response routed via tool-use JSON (verifiable in logs — no free-text routing).
- [ ] `GET /health` returns `{"status": "ok", "ram_gb": <float>, "active_model": <string>, "queue_depth": <int>}`.
- [ ] Sending a brief triggers automatic creation of `projects/{slug}/brief.json` and `PRD.md` without manual intervention.
- [ ] A complete PRD → code → review → test flow runs end-to-end on a "hello world" web app without the owner typing anything after the initial brief.
- [ ] The task queue pauses automatically when RAM exceeds 17GB (verifiable by simulating load and checking `GET /health`).
- [ ] An approval checkpoint blocks pipeline progression; `POST /approvals/respond` with `approved: false` halts the pipeline and surfaces a reason to the owner.
- [ ] A PDF invoice is generated and saved to `projects/{slug}/invoices/` with correct project name, line items, and total.
- [ ] `docker compose -f infra/docker-compose.yml up -d` starts all services (redis, orchestrator, worker, portal, nginx) with no manual steps.
- [ ] GitHub Actions CI runs `pytest` and `ruff check` on every PR and passes green on the generated code.
- [ ] The Next.js portal displays current pipeline stage and pending approvals at `localhost:3000/projects/{slug}`.
- [ ] Only one Ollama model is loaded at a time; model swap is confirmed in Ollama logs between batches of different `model_key` tasks.

---

## 11. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Gemma 4 produces non-compiling code | High | High | Qwen review stage catches syntax errors; failed tests trigger an automatic fix loop (max 3 retries) |
| RAM exceeds 17GB and queue stalls permanently | Med | High | Watchdog resumes at 14GB; Docker memory limits cap container usage; owner notified via `/health` |
| Claude tool-use JSON malformed or missing required fields | Med | High | Pydantic validation on every tool-call response; invalid calls are rejected and re-sent with error context |
| Ollama model not available (pull fails) | Low | High | Phase 1 verification confirms all 3 models pulled before proceeding; fallback to `smollm3:3b` for any failed slot |
| Celery worker crashes mid-task, leaving project in broken state | Med | Med | Tasks are idempotent by design; Celery retries 3x; task state persisted in `tasks.json` for recovery |
| WeasyPrint PDF generation fails on Windows (missing system libs) | Med | Low | WSL2 provides Linux environment for WeasyPrint; Docker container isolates dependencies |
| Generated tests are trivially shallow (all `assert True`) | High | Med | QA system prompt explicitly requires tests to exercise each acceptance criterion; Claude reviews test coverage at checkpoint |

---

## 12. Success Metrics
- **End-to-end time:** A "hello world" API project completes PRD → deployed code in under 30 minutes.
- **Checkpoint interruption rate:** Owner is interrupted exactly 3 times per project (no unplanned blocks).
- **Code compile rate:** Gemma 4's first-pass code compiles and passes basic syntax checks ≥ 70% of the time.
- **RAM stability:** System stays below 17GB threshold during normal pipeline operation 95% of the time.
- **Invoice accuracy:** Generated invoices match project scope and rate card with zero manual corrections required.

---

## 13. Open Questions
- [ ] Should the Celery worker and orchestrator share a single Docker container or run separately? (Separate is cleaner but uses more RAM.)
- [ ] Should the approval notification be an email (requires SMTP config) or a webhook to a chat client (simpler)? Owner to decide before Phase 7.
- [x] ~~Model stack resolved~~ — `qwen3:3b` (engineer+reviewer), `phi4-mini` (product/QA/DevOps), `smollm3:3b` (biz/finance + fallback). All local, all under 2.5GB each.
