# Roadmap: Solo AI Software Company

## Overview

Seven phases take the project from a bare FastAPI skeleton to a fully autonomous AI software factory. Each phase delivers a self-contained, verifiable capability that unblocks the next. The build order mirrors the validated architectural sequence: config and API first, then the queue and local inference layer, then the agents that use it, then the pipeline that connects them, then the Docker stack that ships them, then the owner-facing portal and invoicing, and finally the phase-2 enhancements.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [ ] **Phase 1: Foundation** - FastAPI skeleton with Claude routing, health endpoint, and secrets config is running and routable
- [ ] **Phase 2: Task Queue & Ollama** - Celery + Redis queue with RAM watchdog and Ollama model management is live and stress-tested
- [ ] **Phase 3: Department Agents** - All seven department agents accept tasks, call the correct local model, and return structured output
- [ ] **Phase 4: Pipeline & Checkpoints** - The full PRD-to-deploy pipeline runs autonomously with hard-blocking approval checkpoints and durable state
- [ ] **Phase 5: Infrastructure** - One-command Docker Compose stack is up; CI lints and tests every PR; deploy is gated by manual approval
- [ ] **Phase 6: Finance & Portal** - Owner can monitor and approve the pipeline from a browser tab and receive a PDF invoice per project
- [ ] **Phase 7: P2 Features** - Owner can submit briefs from the browser, track API costs, and get prompted when routing is ambiguous

## Phase Details

### Phase 1: Foundation
**Goal**: Owner can POST a plain-English brief and receive a Claude tool-use routed response from a secured, observable API.
**Depends on**: Nothing (first phase)
**Requirements**: ORCH-01, ORCH-02, ORCH-03, ORCH-04
**Success Criteria** (what must be TRUE):
  1. POST /chat with a plain-English brief returns a Claude-structured JSON response using tool_choice routing — no free-text parsing anywhere in the path
  2. GET /health returns a JSON object containing status, RAM usage in GB, active model, and queue depth
  3. The deterministic routing table resolves every task_type to a model_key without invoking any LLM
  4. The server refuses to start if .env is absent or APPROVAL_WEBHOOK_SECRET is missing
**Plans**: 5 plans

Plans:
- [ ] 01-01-PLAN.md — Wave 0: pytest scaffold (conftest + 4 failing test files)
- [ ] 01-02-PLAN.md — Wave 1: project skeleton + pydantic-settings secrets validation (ORCH-04)
- [ ] 01-03-PLAN.md — Wave 1: routing table + Claude client wrapper (ORCH-01, ORCH-02)
- [ ] 01-04-PLAN.md — Wave 2: FastAPI routes POST /chat + GET /health (ORCH-01, ORCH-02, ORCH-03)
- [ ] 01-05-PLAN.md — Wave 3: human verification checkpoint

### Phase 2: Task Queue & Ollama
**Goal**: Owner can enqueue agent tasks that survive crashes, respect RAM limits, and execute against the correct Ollama model without manual intervention.
**Depends on**: Phase 1
**Requirements**: QUEUE-01, QUEUE-02, QUEUE-03, QUEUE-04, LLM-01, LLM-02, LLM-03, LLM-04
**Success Criteria** (what must be TRUE):
  1. A task submitted twice with the same task_id is processed exactly once (idempotency verified in logs)
  2. A task that fails three times transitions to failed status without manual intervention; retries use exponential backoff
  3. When RSS exceeds 17 GB the queue stops accepting new tasks; when it drops below 14 GB the queue resumes automatically
  4. All three models (qwen3:3b, phi4-mini, smollm3:3b) are pulled and verified at startup; a primary-model failure falls back to smollm3:3b
**Plans**: TBD
**UI hint**: no

### Phase 3: Department Agents
**Goal**: Owner can trigger any department agent by task type and receive a correctly structured, model-appropriate response committed or returned to the pipeline.
**Depends on**: Phase 2
**Requirements**: AGENT-01, AGENT-02, AGENT-03, AGENT-04, AGENT-05, AGENT-06, AGENT-07
**Success Criteria** (what must be TRUE):
  1. Engineering agent writes code from a feature spec and produces a git commit (via GitPython) that includes a corresponding test file
  2. Reviewer agent returns a JSON object with approved (bool) and issues (array) — never free text
  3. QA agent runs pytest against generated code; if tests fail it re-invokes the engineering agent up to three times before escalating
  4. Finance and Biz/Comms agents produce structured invoice data and draft proposals respectively, each routed to smollm3:3b
**Plans**: TBD

### Phase 4: Pipeline & Checkpoints
**Goal**: Owner can send a brief and watch the full PRD-to-deploy flow complete autonomously, pausing only at the three designated approval checkpoints.
**Depends on**: Phase 3
**Requirements**: PIPE-01, PIPE-02, PIPE-03, PIPE-04, PIPE-05
**Success Criteria** (what must be TRUE):
  1. The pipeline stops and waits — does not advance — at each of the three checkpoints (brief confirmation, deploy approval, invoice approval) until the owner responds
  2. POST /approvals/respond with approved:false immediately halts the pipeline and sets project status to halted with no further agent tasks executing
  3. After a simulated worker crash the pipeline resumes from the last persisted tasks.json entry rather than restarting from scratch
  4. Every code commit in the output repository is accompanied by a test file; brief.json, PRD.md, tasks.json, and logs/ are present for every completed project
**Plans**: TBD

### Phase 5: Infrastructure
**Goal**: Owner can start the entire system with one command and have every pull request automatically linted, tested, and protected by a manual deploy gate.
**Depends on**: Phase 4
**Requirements**: INFRA-01, INFRA-02, INFRA-03
**Success Criteria** (what must be TRUE):
  1. docker compose up -d brings all five services (redis, orchestrator, worker, portal, nginx) online with no manual steps beyond setting .env
  2. Opening a pull request triggers a GitHub Actions workflow that runs pytest and ruff; a failing check blocks the merge button
  3. A passing CI run does not automatically deploy — the GitHub environment approval gate must be manually approved before deployment proceeds
**Plans**: TBD

### Phase 6: Finance & Portal
**Goal**: Owner can view live pipeline status, approve checkpoints, and download a PDF invoice — all from a browser tab without touching the terminal.
**Depends on**: Phase 5
**Requirements**: FIN-01, PORTAL-01, PORTAL-02
**Success Criteria** (what must be TRUE):
  1. Navigating to localhost:3000/projects/{slug} shows the current pipeline stage, project status, and any pending approvals — updating within 10 seconds of a state change
  2. Clicking approve or reject on a checkpoint in the portal sends the decision to the backend and the pipeline advances or halts accordingly
  3. A completed project produces a PDF invoice saved to projects/{slug}/invoices/ generated by Jinja2 and WeasyPrint inside Docker
**Plans**: TBD
**UI hint**: yes

### Phase 7: P2 Features
**Goal**: Owner can submit new briefs from the browser, inspect per-project API costs, and receive a routing suggestion when Claude is uncertain about a task's department.
**Depends on**: Phase 6
**Requirements**: P2-01, P2-02, P2-03
**Success Criteria** (what must be TRUE):
  1. Owner can fill a form on the portal and submit a brief without using curl or Postman
  2. Each project page displays cumulative Claude token usage and an estimated USD cost derived from logged token counts
  3. When the routing engine cannot confidently map a task_type, it surfaces the ambiguity to the owner with at least one suggested department rather than silently defaulting
**Plans**: TBD
**UI hint**: yes

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4 → 5 → 6 → 7

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 0/5 | Not started | - |
| 2. Task Queue & Ollama | 0/TBD | Not started | - |
| 3. Department Agents | 0/TBD | Not started | - |
| 4. Pipeline & Checkpoints | 0/TBD | Not started | - |
| 5. Infrastructure | 0/TBD | Not started | - |
| 6. Finance & Portal | 0/TBD | Not started | - |
| 7. P2 Features | 0/TBD | Not started | - |
