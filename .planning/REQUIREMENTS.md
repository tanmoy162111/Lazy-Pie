# Requirements: Solo AI Software Company

**Defined:** 2026-04-19
**Core Value:** Owner sends one chat message and receives production-ready, tested, deployed software — interrupted only at 3 explicit approval checkpoints.

## v1 Requirements

### Orchestration

- [ ] **ORCH-01**: Owner sends plain-English brief via POST /chat and Claude routes it using structured tool-use JSON (tool_choice: any — never free text)
- [ ] **ORCH-02**: Deterministic routing table maps every task_type → model_key without LLM inference
- [ ] **ORCH-03**: GET /health returns status, RAM usage (GB), active model, queue depth
- [ ] **ORCH-04**: All secrets loaded from .env only; APPROVAL_WEBHOOK_SECRET validated on every approval request

### Task Queue

- [ ] **QUEUE-01**: Celery + Redis task queue manages async agent tasks with schema: task_id, task_type, model_key, project_id, payload, status
- [ ] **QUEUE-02**: Failed tasks retry up to 3 times with exponential backoff before becoming failed
- [ ] **QUEUE-03**: Tasks are idempotent — re-enqueuing an existing task_id is a no-op
- [ ] **QUEUE-04**: RAM watchdog pauses queue above 17GB RSS and resumes below 14GB automatically

### Local Inference

- [ ] **LLM-01**: Ollama client loads/unloads models dynamically; only one model loaded at a time
- [ ] **LLM-02**: Tasks batched by model_key to minimise cold-swap frequency
- [ ] **LLM-03**: Model fallback to smollm3:3b when primary model fails to load
- [ ] **LLM-04**: All three models (qwen3:3b, phi4-mini, smollm3:3b) pulled and verified at startup

### Department Agents

- [ ] **AGENT-01**: Engineering agent (qwen3:3b) writes code from feature specs and commits via GitPython
- [ ] **AGENT-02**: Reviewer agent (qwen3:3b) reviews code and returns structured {approved, issues[]} JSON
- [ ] **AGENT-03**: Product agent (phi4-mini) writes PRD.md from confirmed brief
- [ ] **AGENT-04**: QA agent (phi4-mini) generates test suite and runs pytest; failed tests trigger code fix loop (max 3 rounds)
- [ ] **AGENT-05**: DevOps agent (phi4-mini) generates Dockerfile and GitHub Actions CI workflow per project
- [ ] **AGENT-06**: Finance agent (smollm3:3b) generates structured invoice data from project scope and rate_card.json
- [ ] **AGENT-07**: Biz/Comms agent (smollm3:3b) drafts proposals and client-facing status updates

### Pipeline & Checkpoints

- [ ] **PIPE-01**: Pipeline blocks at 3 checkpoints: brief confirmation, deploy approval, invoice approval
- [ ] **PIPE-02**: POST /approvals/respond with approved:false halts pipeline and sets project status to halted
- [ ] **PIPE-03**: Full PRD → code → review → QA → DevOps → deploy flow runs autonomously between checkpoints
- [ ] **PIPE-04**: Project state persisted as files: brief.json, PRD.md, tasks.json, logs/, invoices/
- [ ] **PIPE-05**: Every code commit includes a corresponding test file

### Infrastructure

- [ ] **INFRA-01**: docker compose up -d starts all 5 services (redis, orchestrator, worker, portal, nginx) with no manual steps
- [ ] **INFRA-02**: GitHub Actions CI runs pytest + ruff on every PR
- [ ] **INFRA-03**: GitHub Actions deploy is gated by GitHub environment manual approval

### Finance & Portal

- [ ] **FIN-01**: PDF invoice generated via Jinja2 + WeasyPrint (inside Docker) and saved to projects/{slug}/invoices/
- [ ] **PORTAL-01**: Next.js portal shows project status, pipeline stage, and pending approvals at localhost:3000/projects/{slug}
- [ ] **PORTAL-02**: Owner can approve/reject checkpoints from the portal without using terminal

## v2 Requirements

### P2 Features

- **P2-01**: Brief submission form on portal — start project from browser tab
- **P2-02**: Per-project API cost tracking (Claude token counts + estimated USD cost)
- **P2-03**: Ambiguous task routing surfaces uncertainty to owner with suggested department

## Out of Scope

| Feature | Reason |
|---|---|
| Multi-user / team collaboration | Single-owner system; adds auth complexity with no value |
| External client-facing SaaS | Portal is owner's internal dashboard only |
| Real-time pair programming | Agents run autonomously; interactive sessions out of scope |
| Mobile app generation | Scope limited to web apps, APIs, CLI tools |
| Fine-tuning local models | Ollama models used as-is |
| Payment collection | Invoice PDF only; no payment processing |
| WebSocket real-time updates | 10s polling sufficient for single user |
| LangChain / agent frameworks | Direct Anthropic SDK + Ollama SDK; no abstraction layer needed |

## Traceability

| Requirement | Phase | Status |
|---|---|---|
| ORCH-01 | Phase 1: Foundation | Pending |
| ORCH-02 | Phase 1: Foundation | Pending |
| ORCH-03 | Phase 1: Foundation | Pending |
| ORCH-04 | Phase 1: Foundation | Pending |
| QUEUE-01 | Phase 2: Task Queue & Ollama | Pending |
| QUEUE-02 | Phase 2: Task Queue & Ollama | Pending |
| QUEUE-03 | Phase 2: Task Queue & Ollama | Pending |
| QUEUE-04 | Phase 2: Task Queue & Ollama | Pending |
| LLM-01 | Phase 2: Task Queue & Ollama | Pending |
| LLM-02 | Phase 2: Task Queue & Ollama | Pending |
| LLM-03 | Phase 2: Task Queue & Ollama | Pending |
| LLM-04 | Phase 2: Task Queue & Ollama | Pending |
| AGENT-01 | Phase 3: Department Agents | Pending |
| AGENT-02 | Phase 3: Department Agents | Pending |
| AGENT-03 | Phase 3: Department Agents | Pending |
| AGENT-04 | Phase 3: Department Agents | Pending |
| AGENT-05 | Phase 3: Department Agents | Pending |
| AGENT-06 | Phase 3: Department Agents | Pending |
| AGENT-07 | Phase 3: Department Agents | Pending |
| PIPE-01 | Phase 4: Pipeline & Checkpoints | Pending |
| PIPE-02 | Phase 4: Pipeline & Checkpoints | Pending |
| PIPE-03 | Phase 4: Pipeline & Checkpoints | Pending |
| PIPE-04 | Phase 4: Pipeline & Checkpoints | Pending |
| PIPE-05 | Phase 4: Pipeline & Checkpoints | Pending |
| INFRA-01 | Phase 5: Infrastructure | Pending |
| INFRA-02 | Phase 5: Infrastructure | Pending |
| INFRA-03 | Phase 5: Infrastructure | Pending |
| FIN-01 | Phase 6: Finance & Portal | Pending |
| PORTAL-01 | Phase 6: Finance & Portal | Pending |
| PORTAL-02 | Phase 6: Finance & Portal | Pending |
| P2-01 | Phase 7: P2 Features | Pending |
| P2-02 | Phase 7: P2 Features | Pending |
| P2-03 | Phase 7: P2 Features | Pending |
