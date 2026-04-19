# Solo AI Software Company

## What This Is

A fully autonomous AI software factory for a single owner. The owner describes a software idea in plain English via chat, and a team of specialised AI agents handles every downstream step — PRD writing, architecture, code generation, code review, QA, DevOps, deployment, and invoicing — with no manual coding required. The system runs on local Windows 11 hardware using a mix of local Ollama models and the Claude API.

## Core Value

The owner sends one chat message and receives production-ready, tested, deployed software — interrupted only at 3 explicit approval checkpoints.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Owner can send a plain-English brief via POST /chat and receive a structured response routed via Claude tool-use JSON
- [ ] Claude orchestrates all task routing using structured tool calls (never free-text parsing)
- [ ] Celery + Redis task queue manages async agent tasks with schema: task_id, task_type, model_key, project_id, payload, status
- [ ] Deterministic routing table maps task_type → model_key without LLM inference
- [ ] Ollama client dynamically loads/unloads models (one at a time); tasks batched by model_key
- [ ] RAM watchdog pauses queue above 17GB RSS, resumes below 14GB
- [ ] Pipeline blocks at 3 checkpoints: brief confirmation, deploy approval, invoice approval
- [ ] Project state persisted as files: brief.json, PRD.md, tasks.json, logs/, invoices/
- [ ] Every code commit includes a corresponding test file
- [ ] Phi-4-mini generates Dockerfile and GitHub Actions CI/CD for every project
- [ ] Llama3.1:8b (SmolLM3) generates PDF invoice via Jinja2 + WeasyPrint
- [ ] Next.js portal shows project status, pipeline stage, and pending approvals at localhost:3000
- [ ] GET /health returns status, RAM usage, active model, queue depth
- [ ] Full Docker Compose stack starts all 5 services with one command
- [ ] GitHub Actions CI runs pytest + ruff on every PR

### Out of Scope

- Multi-user / team collaboration — single-owner system only
- External client-facing SaaS product — portal is owner's internal dashboard only
- Real-time pair programming — agents run autonomously, not interactively
- Mobile app generation — web apps, APIs, and CLI tools only
- Fine-tuning or training local models — Ollama models used as-is
- Payment collection — invoice PDF only, no payment processing

## Context

- **Owner:** Solo developer, no prior multi-agent pipeline experience
- **Hardware:** Windows 11, Ryzen 5 5000 (CPU-only, no GPU), 20GB RAM, 512GB SSD
- **Local model runtime:** ~20-30 tok/s on CPU for 3B models
- **Estimated pipeline time:** 6-9 minutes for a medium project (5-6 features)
- **PRD:** docs/prd-solo-ai-company.md (v1.1, approved 2026-04-19)
- **Issues:** docs/issues-solo-ai-company.md (19 issues, 51 pts, 7 phases)
- **Prior planning:** Full grill-me → shannon → PRD → issues pipeline completed before GSD init

## Constraints

- **RAM:** 20GB total — max ~2.5GB per local model; one model loaded at a time; Docker + OS takes ~4GB
- **CPU:** No GPU — all local inference on CPU; 3B models chosen for ~20-30 tok/s speed
- **API cost:** Claude API only (already budgeted); no additional cloud model APIs
- **Platform:** Windows 11 with Docker Desktop + WSL2 — Linux install commands won't work natively
- **Concurrency:** Max 2 Celery workers to stay within RAM budget

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Claude tool-use JSON for all routing | Free-text routing is fragile and hallucination-prone | — Pending |
| qwen3:3b for engineer + reviewer | Qwen3 excels at coding; same model for both saves model swap | — Pending |
| phi4-mini for PRD/QA/DevOps | Strong reasoning at ~2.5GB; fits RAM budget comfortably | — Pending |
| smollm3:3b for biz/finance + fallback | Lightweight text generation; also serves as universal fallback | — Pending |
| Dropped Codex CLI | Requires OpenAI key; replaced with local Gemma/Qwen | — Pending |
| Dropped Minimax 2.7 | Not reliably available on Ollama; replaced with smollm3:3b | — Pending |
| Dropped Kimi K2 | Full model too large for 20GB RAM; no confirmed small local variant | — Pending |
| Task batching by model_key | Minimises Ollama cold-swap latency; groups qwen3 → phi4mini → smollm3 | — Pending |
| WeasyPrint runs in Docker | Requires Linux libs; Docker container provides WSL2 Linux environment | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-19 after initialization*
