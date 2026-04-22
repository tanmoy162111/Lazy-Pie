# PRD: Solo AI Software Company v2.0
**Status:** Draft
**Author:** Tanmoy Kumar Saha
**Date:** 2026-04-22
**Version:** 2.0

---

## 1. Problem Statement

A solo software company owner wants to focus on business development, client relationships, and strategy rather than writing code. The owner needs an autonomous AI software factory that handles everything a 50-person software company does — from idea intake through PRD generation, architecture, coding, testing, code review, QA, DevOps, deployment, and marketing — with minimal manual intervention. The system must run on local Windows 11 hardware (20GB RAM, CPU-only) using opencode as the primary orchestrator with Claude API for high-level judgment and Ollama for local inference.

---

## 2. Goals

- The owner can describe any software idea in plain English via opencode and receive a deployed codebase without writing code manually.
- The pipeline completes a standard feature (brief → PRD → code → review → tests → deploy) with exactly 3 approval checkpoints.
- Each department agent produces output that the next agent can consume without manual reformatting.
- The system runs entirely on local hardware (Windows 11, 20GB RAM) with Claude API calls minimized to high-level judgment tasks only.
- CI/CD deploys to production servers automatically upon approval.
- Marketing content (proposals, emails, social posts) is auto-generated for each project.

---

## 3. Non-Goals (Out of Scope)

- Multi-user or team collaboration — single-owner system only.
- Real-time interactive coding sessions — agents run autonomously.
- Mobile app generation — scope limited to web apps, APIs, CLI tools.
- Fine-tuning or training local models — Ollama models used as-is.
- Payment processing — invoice generation produces PDF only; payment collection handled by owner.
- External client-facing SaaS portal — client portal is for owner's project tracking only.

---

## 4. User Stories

**Must Have (P0)**

- As the owner, I want to send a plain-English project brief via opencode so that the system automatically generates a PRD without me writing it.
- As the owner, I want Ollama (qwen3:3b) to write working code from the PRD so that I receive a committed codebase without coding manually.
- As the owner, I want Ollama (qwen3:3b) to review the generated code so that bugs and style issues are caught before QA.
- As the owner, I want Ollama (phi4-mini) to generate and run a test suite so that I know the code meets the acceptance criteria before deployment.
- As the owner, I want to approve or reject each of the 3 checkpoints via a simple response so that I stay in control of the pipeline.
- As the owner, I want the orchestrator to use structured tool-call patterns when routing tasks so that agent handoffs are deterministic and never silently fail.
- As the owner, I want GitHub Actions CI/CD to deploy to my production server upon approval so that code goes live without manual intervention.
- As the owner, I want marketing content generated for each project so that I have ready-to-use proposals and social posts.

**Should Have (P1)**

- As the owner, I want smollm3:3b to draft client-facing emails and communications so that I can update clients without writing copy.
- As the owner, I want to view all active projects and their pipeline stage in the Next.js portal so that I can monitor progress at a glance.
- As the owner, I want a RAM watchdog to pause the task queue automatically when usage exceeds 17GB so that my system never crashes.
- As the owner, I want Ollama to generate Dockerfiles and GitHub Actions workflows so that every project ships with working CI/CD.
- As the owner, I want marketing proposals generated so that I can send them to prospects immediately.

**Nice to Have (P2)**

- As the owner, I want per-project cost tracking (API call counts, estimated cost) so that I can see what each project costs to build.
- As the owner, I want a web form to submit briefs so that I can start projects from a browser instead of terminal.

---

## 5. Functional Requirements

1. The system shall expose a chat interface (opencode) that accepts plain-English messages and routes them through structured task queues.
2. The system shall maintain a task queue (Celery + Redis) where each task carries: `task_id`, `task_type`, `model_key`, `project_id`, `payload`, `status`.
3. The system shall route tasks to the correct model based on `task_type` using a deterministic routing table.
4. The system shall load and unload Ollama models dynamically; only one model may be loaded at a time; tasks must be batched by `model_key` to minimise cold-swap frequency.
5. The system shall pause the task queue when total process RSS exceeds 17GB and resume automatically when RSS drops below 14GB.
6. The system shall present exactly 3 approval checkpoints: brief confirmation, deploy approval, and marketing approval.
7. The system shall persist each project's state as structured files: `projects/{slug}/brief.json`, `PRD.md`, `tasks.json`, `logs/`, `marketing/`.
8. The system shall generate test files alongside every code commit; no code shall be marked complete without corresponding tests.
9. The system shall generate a Dockerfile and CI workflow (GitHub Actions) for every project.
10. The system shall generate marketing content (proposal, social post, email) for each project.
11. The Next.js client portal shall display project status, current pipeline stage, and pending approvals at `localhost:3000/projects/{slug}`.
12. The orchestrator shall expose `GET /health` returning system status, RAM usage (GB), active model, and queue depth.
13. The system shall deploy to production servers via GitHub Actions upon deploy approval.

---

## 6. Non-Functional Requirements

- **Performance:** Each local LLM inference call (code, review, test) shall complete within 3 minutes. Pipeline stage transitions shall add no more than 5 seconds overhead.
- **Security:** All secrets (API keys, deployment keys) shall be loaded from `.env` only; never hardcoded.
- **Reliability:** If an Ollama inference call fails, the task shall be retried up to 3 times with exponential backoff before being marked failed.
- **Scalability:** Single concurrent user; task concurrency limited to 2 Celery workers to stay within RAM budget.
- **Portability:** All services (orchestrator, worker, portal, redis) shall run via Docker Compose.

---

## 7. Technical Approach

- **Orchestration:** opencode as primary interface + FastAPI backend for task management
- **Backend:** Python 3.11, FastAPI (orchestrator API), Celery (async task queue), Redis (broker + result backend)
- **Frontend:** Next.js 14 (TypeScript), served at port 3000
- **Local inference:** Ollama (native Windows), models loaded on demand, one at a time
- **Cloud inference:** Anthropic SDK, Claude Sonnet 4.6, used sparingly for high-level judgment
- **Infrastructure:** Docker Desktop (Windows) + WSL2 backend, Docker Compose
- **CI/CD:** GitHub Actions with deployment to production server (VPS/cloud)
- **Agents:**
  - CEO/Orchestrator: opencode + Claude API (minimal)
  - Engineer + Reviewer: qwen3:3b (Ollama)
  - PRD + QA + DevOps: phi4-mini (Ollama)
  - Biz + Marketing + Fallback: smollm3:3b (Ollama)

**Model Routing Table:**

| Task Type | Model | When to Use |
|-----------|-------|-------------|
| `code_write` | qwen3:3b | Primary code generation |
| `code_review` | qwen3:3b | Code review and quality check |
| `prd` | phi4-mini | PRD generation from brief |
| `qa` | phi4-mini | Test generation |
| `devops` | phi4-mini | Dockerfile, CI workflow generation |
| `marketing` | smollm3:3b | Proposals, emails, social posts |
| `reasoning` | claude-sonnet-4-6 | Complex decisions, checkpoint approval logic |
| `fallback` | smollm3:3b | Any failed task retry |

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
  "status": "briefing | scoping | building | testing | deploying | marketing | complete"
}
```

**New: `projects/{slug}/tasks.json`**
```json
[{
  "task_id": "string",
  "task_type": "prd | code_write | code_review | qa | devops | marketing",
  "model_key": "qwen3 | phi4mini | smollm3 | claude",
  "status": "queued | in_progress | complete | failed",
  "input": "string",
  "output": "string | null",
  "retries": 0,
  "created_at": "ISO8601",
  "completed_at": "ISO8601 | null"
}]
```

**New: `projects/{slug}/checkpoints.json`**
```json
{
  "brief_approved": { "status": "pending | approved | rejected", "approved_at": "ISO8601 | null" },
  "deploy_approved": { "status": "pending | approved | rejected", "approved_at": "ISO8601 | null" },
  "marketing_approved": { "status": "pending | approved | rejected", "approved_at": "ISO8601 | null" }
}
```

**New: `projects/{slug}/marketing/`**
```
proposal.md
email_draft.md
social_post.md
```

---

## 9. API Changes

**New endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/projects` | Create new project from brief |
| `GET` | `/projects/{slug}` | Get project status |
| `GET` | `/projects` | List all projects |
| `GET` | `/checkpoints` | List all pending approvals |
| `POST` | `/checkpoints/{slug}/{checkpoint}` | Approve or reject checkpoint |
| `GET` | `/tasks` | List all tasks with status |
| `GET` | `/health` | System status, RAM, active model, queue depth |
| `POST` | `/webhook/approval` | External webhook for approvals |

---

## 10. Acceptance Criteria

- [ ] opencode accepts a plain-English brief and triggers project creation without manual file operations.
- [ ] `GET /health` returns `{"status": "ok", "ram_gb": <float>, "active_model": <string>, "queue_depth": <int>}`.
- [ ] Sending a brief triggers automatic creation of `projects/{slug}/brief.json` and `PRD.md` via phi4-mini.
- [ ] qwen3:3b generates code from PRD and commits to git without owner typing.
- [ ] qwen3:3b reviews generated code and flags issues before QA.
- [ ] phi4-mini generates tests that execute and pass.
- [ ] 3 approval checkpoints pause the pipeline: brief → deploy → marketing.
- [ ] `POST /checkpoints/{slug}/{checkpoint}` with `approved: true` resumes pipeline; `approved: false` halts.
- [ ] GitHub Actions CI runs pytest and ruff on every generated PR.
- [ ] GitHub Actions CD deploys to production server upon deploy approval.
- [ ] Marketing content (proposal, email, social) generated for each project.
- [ ] Next.js portal displays project status at `localhost:3000/projects/{slug}`.
- [ ] Only one Ollama model loaded at a time; model swap confirmed in logs.
- [ ] Task queue pauses at 17GB RAM, resumes at 14GB.

---

## 11. Risks and Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| qwen3:3b produces non-compiling code | High | High | Code review stage catches errors; failed tests trigger retry loop (max 3) |
| RAM exceeds 17GB permanently | Med | High | Watchdog resumes at 14GB; Docker memory limits cap container usage |
| Ollama model not available | Low | High | Verify all models pulled in Phase 1; fallback to smollm3:3b |
| Celery worker crashes mid-task | Med | Med | Tasks idempotent; Celery retries 3x; state persisted in tasks.json |
| Generated tests shallow (assert True) | High | Med | QA prompt requires tests for each acceptance criterion |
| CI/CD deployment target undefined | High | High | User must provide server details (VPS IP, SSH key, deploy script) |
| Marketing content quality poor | Med | Low | Human approval gate catches poor content before use |

---

## 12. Success Metrics

- **End-to-end time:** Standard project completes brief → deployed code in under 60 minutes.
- **Checkpoint interruptions:** Exactly 3 per project (brief, deploy, marketing).
- **Code compile rate:** First-pass code compiles and passes syntax checks ≥ 70%.
- **RAM stability:** System stays below 17GB threshold 95% of the time.
- **Deployment success:** GitHub Actions deploy succeeds ≥ 90% of the time.
- **Marketing coverage:** 100% of projects receive generated marketing content.

---

## 13. Open Questions

- [ ] What is the production deployment target? (VPS provider, SSH key, deploy script)
- [ ] Should approval notifications be webhook to chat client or email?
- [ ] Should the Next.js portal be password-protected?
- [ ] Should marketing content be auto-posted to social media or just generated?
