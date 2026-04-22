# Build Spec: Solo AI Software Company v2.0

**Date:** 2026-04-22
**Based on:** PRD v2.0, 19 Issues
**Status:** Ready for Execution

---

## 1. Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         SOLO AI COMPANY v2.0                           │
└─────────────────────────────────────────────────────────────────────────┘

                                    ┌──────────────┐
                                    │   opencode   │
                                    │  (User I/F) │
                                    └──────┬───────┘
                                           │
                                           ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         FASTAPI ORCHESTRATOR                           │
│                         (localhost:8000)                               │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │
│  │ /projects   │  │ /checkpoints│  │   /tasks    │  │  /health   │ │
│  │ POST/GET    │  │ GET/POST    │  │ GET/POST    │  │   GET      │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
                                           │
                    ┌──────────────────────┼──────────────────────┐
                    │                      │                      │
                    ▼                      ▼                      ▼
          ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
          │   REDIS         │    │  CELERY WORKER  │    │   NEXT.JS       │
          │  (Broker +      │    │  (Task Runner)  │    │   PORTAL        │
          │   Result Bkend) │    │  --concurrency=2│    │  (localhost:3000│
          └─────────────────┘    └────────┬────────┘    └─────────────────┘
                                           │
              ┌─────────────────────────────┼─────────────────────────────┐
              │                             │                             │
              ▼                             ▼                             ▼
    ┌──────────────────┐         ┌──────────────────┐        ┌──────────────────┐
    │  OLLAMA          │         │  OLLAMA          │        │  OLLAMA          │
    │  qwen3:3b       │         │  phi4-mini       │        │  smollm3:3b      │
    │  (Code + Review)│         │  (PRD + QA +     │        │  (Marketing +    │
    │                  │         │   DevOps)        │        │   Fallback)      │
    └──────────────────┘         └──────────────────┘        └──────────────────┘
              │                             │                             │
              └─────────────────────────────┼─────────────────────────────┘
                                            │
                    ┌───────────────────────┼───────────────────────┐
                    │                       │                       │
                    ▼                       ▼                       ▼
          ┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
          │  Project Files  │    │  GitHub Actions │    │  Production     │
          │  projects/{slug}/│    │  CI/CD          │    │  Server         │
          │  - brief.json   │    │  - ci.yml       │    │  (VPS/Cloud)    │
          │  - PRD.md       │    │  - deploy.yml  │    │                 │
          │  - tasks.json   │    └─────────────────┘    └─────────────────┘
          │  - checkpoints.json                                           │
          │  - marketing/                                                 │
          └────────────────────────────────────────────────────────────────┘
```

---

## 2. Full File Tree

```
lazy-pie/
├── CLAUDE.md                     # Project context (updated)
├── .env.example                  # Environment template
├── docker-compose.yml             # Full stack orchestration
│
├── orchestrator/                  # FastAPI backend
│   ├── __init__.py
│   ├── main.py                   # FastAPI app entry
│   ├── config.py                 # Pydantic settings
│   ├── models.py                 # Pydantic models
│   ├── router.py                 # Task routing table
│   ├── health.py                 # Health endpoint + RAM monitoring
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── projects.py           # POST/GET /projects
│   │   ├── checkpoints.py        # Approval checkpoints
│   │   ├── tasks.py              # Task management
│   │   └── chat.py               # opencode integration
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── storage.py            # Project file persistence
│   │   ├── watchdog.py           # RAM monitoring
│   │   └── checkpoint_manager.py # Approval state machine
│   │
│   └── requirements.txt          # Python dependencies
│
├── worker/                        # Celery worker
│   ├── __init__.py
│   ├── celery_app.py             # Celery config
│   ├── config.py                 # Worker settings
│   │
│   ├── tasks/
│   │   ├── __init__.py
│   │   ├── base.py               # Base task with retry
│   │   ├── prd_task.py          # PRD generation (phi4-mini)
│   │   ├── code_task.py         # Code generation (qwen3:3b)
│   │   ├── review_task.py       # Code review (qwen3:3b)
│   │   ├── qa_task.py           # Test generation (phi4-mini)
│   │   ├── devops_task.py       # Dockerfile + CI (phi4-mini)
│   │   └── marketing_task.py    # Marketing (smollm3:3b)
│   │
│   └── requirements.txt
│
├── ollama_client/                 # Ollama wrapper
│   ├── __init__.py
│   ├── client.py                 # Model management
│   ├── chat.py                   # Chat interface
│   └── prompts/                  # Prompt templates
│       ├── prd_prompt.txt
│       ├── code_prompt.txt
│       ├── review_prompt.txt
│       ├── qa_prompt.txt
│       ├── devops_prompt.txt
│       └── marketing_prompt.txt
│
├── portal/                        # Next.js frontend
│   ├── package.json
│   ├── tsconfig.json
│   ├── next.config.js
│   ├── tailwind.config.ts
│   ├── postcss.config.js
│   │
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx          # Project list
│   │   │   ├── globals.css
│   │   │   │
│   │   │   └── projects/
│   │   │       ├── page.tsx     # Project list
│   │   │       └── [slug]/
│   │   │           └── page.tsx # Project detail
│   │   │
│   │   ├── components/
│   │   │   ├── ProjectCard.tsx
│   │   │   ├── PipelineStage.tsx
│   │   │   ├── ApprovalButtons.tsx
│   │   │   └── StatusBadge.tsx
│   │   │
│   │   └── lib/
│   │       ├── api.ts           # API client
│   │       └── utils.ts
│   │
│   └── public/
│
├── infra/
│   ├── docker-compose.yml        # Main compose file
│   ├── Dockerfile.orchestrator
│   ├── Dockerfile.worker
│   ├── Dockerfile.portal
│   └── nginx.conf
│
└── .github/
    └── workflows/
        ├── ci.yml                # CI: pytest + ruff
        └── deploy.yml            # CD: production deploy

projects/                         # Generated per-project (runtime)
└── {slug}/
    ├── brief.json
    ├── PRD.md
    ├── tasks.json
    ├── checkpoints.json
    ├── logs/
    │   └── review.md
    ├── marketing/
    │   ├── proposal.md
    │   ├── email_draft.md
    │   └── social_post.md
    └── [generated code files]
```

---

## 3. Key Interfaces & Contracts

### 3.1 Task Routing Table

```python
# orchestrator/router.py

ROUTING_TABLE: dict[str, str] = {
    "prd": "phi4-mini",
    "code_write": "qwen3:3b",
    "code_review": "qwen3:3b",
    "qa": "phi4-mini",
    "devops": "phi4-mini",
    "marketing": "smollm3:3b",
    "reasoning": "claude-sonnet-4-6",
    "fallback": "smollm3:3b",
}
```

### 3.2 Task Model

```python
# orchestrator/models.py

from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class Task(BaseModel):
    task_id: str
    task_type: str  # prd, code_write, code_review, qa, devops, marketing
    model_key: str  # qwen3, phi4mini, smollm3, claude
    project_id: str
    status: str  # queued, in_progress, complete, failed
    input: str
    output: Optional[str] = None
    retries: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None
```

### 3.3 Checkpoint State Machine

```python
# orchestrator/models.py

class Checkpoint(BaseModel):
    brief: CheckpointStatus
    deploy: CheckpointStatus
    marketing: CheckpointStatus

class CheckpointStatus(BaseModel):
    status: str  # pending, approved, rejected
    approved_at: Optional[datetime] = None
    rejected_reason: Optional[str] = None
```

### 3.4 Health Response

```python
# orchestrator/health.py

class HealthResponse(BaseModel):
    status: str  # ok, degraded, paused
    ram_gb: float
    active_model: Optional[str]
    queue_depth: int
    checkpoint_paused: Optional[str] = None
```

### 3.5 Celery Task Signature

```python
# worker/tasks/base.py

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    retry_backoff=True,
    retry_backoff_max=600,
)
def base_task(self, task_type: str, project_id: str, payload: dict):
    """Base task with retry logic and model swapping."""
    # 1. Load appropriate model
    # 2. Execute task
    # 3. Update tasks.json
    # 4. Check for checkpoint pause
```

---

## 4. Risk Register

| # | Risk | Likelihood | Impact | Mitigation | Owner |
|---|------|------------|--------|------------|-------|
| 1 | qwen3:3b generates non-compiling code | High | High | Code review task catches errors; QA task retries max 3 times | Agent |
| 2 | RAM exceeds 17GB, queue stalls | Medium | High | Watchdog pauses at 17GB, resumes at 14GB; Docker memory limits | System |
| 3 | Ollama model unavailable | Low | High | Pre-verify all models pulled; fallback to smollm3:3b | Infra |
| 4 | Celery worker crashes mid-task | Medium | Medium | Tasks idempotent; retry 3x; state persisted in tasks.json | System |
| 5 | Generated tests are shallow (assert True) | High | Medium | QA prompt requires tests per acceptance criterion; human reviews | Agent |
| 6 | CI/CD deployment target undefined | High | High | User must provide server details before Phase 3 | User |
| 7 | opencode routing ambiguous | Medium | Medium | Fallback to Claude API for complex decisions | Agent |
| 8 | Checkpoint state inconsistent | Low | Medium | State machine validation; checkpoints.json single source | System |

---

## 5. Implementation Order

### Phase 1: Foundation (Issues #1-5)
1. Docker Compose stack (#1)
2. FastAPI backend + health (#2)
3. Celery + Redis (#3)
4. Ollama client (#4)
5. Project storage (#5)

### Phase 2: Core Pipeline (Issues #6-11)
6. Task routing + queue (#6)
7. Project API (#7)
8. PRD generation (#8)
9. Code generation (#9)
10. Code review (#10)
11. QA tests (#11)

### Phase 3: DevOps & Marketing (Issues #12-15)
12. DevOps (Dockerfile + CI) (#12)
13. Approval checkpoints (#13)
14. Next.js portal (#14)
15. GitHub Actions deploy (#15)

### Phase 4: Polish (Issues #16-19)
16. Marketing content (#16)
17. RAM watchdog (#17)
18. opencode integration (#18)
19. E2E testing (#19)

---

## 6. Acceptance Criteria Summary

| Issue | Criterion |
|-------|-----------|
| #1 | `docker compose up -d` starts 5 services |
| #2 | GET /health returns correct format |
| #3 | Celery tasks execute with retry |
| #4 | Ollama model swap works |
| #5 | Project files created correctly |
| #6 | Tasks routed to correct models |
| #7 | Project CRUD API works |
| #8 | PRD.md generated from brief |
| #9 | Code generated from PRD |
| #10 | Code review flags issues |
| #11 | Tests generated and pass |
| #12 | Dockerfile + CI generated |
| #13 | 3 checkpoints pause pipeline |
| #14 | Portal shows project status |
| #15 | Deploy to production works |
| #16 | Marketing content generated |
| #17 | RAM watchdog pauses/resumes |
| #18 | opencode chat works |
| #19 | E2E pipeline passes |

---

**Spec approved?** (y/n)

Once approved, proceed to **Phase 2: Execution** — /superpowers:write-plan
