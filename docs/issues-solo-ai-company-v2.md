# Issues: Solo AI Software Company v2.0

---

## Phase 1: Foundation & Infrastructure

### Issue #1: Set up Docker Compose stack with all services
**Type:** infra
**Priority:** P0
**Estimate:** 3 story points
**Labels:** infra
**Depends on:** —
**Blocks:** #2, #3, #4, #5

#### Description
Create docker-compose.yml with orchestrator (FastAPI), Celery worker, Redis, Next.js portal, and nginx reverse proxy. All services run in Docker on WSL2.

#### Acceptance Criteria
- [ ] `docker compose up -d` starts all 5 services without error
- [ ] Services can communicate via Docker network
- [ ] Orchestrator accessible at localhost:8000
- [ ] Portal accessible at localhost:3000

#### Technical Notes
- Use official images: python:3.11-slim, redis:7-alpine, node:20-alpine, nginx:alpine
- Celery worker runs with --concurrency=2
- Redis uses port 6379 internally

#### Test Requirements
- Integration tests required: yes — verify all services start and health checks pass

---

### Issue #2: Create FastAPI backend structure with health endpoint
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #1
**Blocks:** #6, #7

#### Description
Create FastAPI application with project structure, config loading, and GET /health endpoint returning system status.

#### Acceptance Criteria
- [ ] GET /health returns {"status": "ok", "ram_gb": float, "active_model": string, "queue_depth": int}
- [ ] Pydantic settings loaded from .env
- [ ] CORS configured for localhost:3000

#### Technical Notes
- Create app/ directory with main.py, config.py, models.py
- Use pydantic-settings for config

#### Test Requirements
- Unit tests required: yes — test health endpoint response format

---

### Issue #3: Implement Celery task queue with Redis broker
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #1
**Blocks:** #6, #7

#### Description
Set up Celery with Redis as broker and result backend. Create base task structure with retry logic.

#### Acceptance Criteria
- [ ] Celery worker connects to Redis broker
- [ ] Tasks can be enqueued and executed
- [ ] Failed tasks retry 3 times with exponential backoff
- [ ] Task status trackable via result backend

#### Technical Notes
- Create tasks/ directory with base.py
- Use @shared_task decorator
- Configure retry policy: max_retries=3, interval_start=0.2

#### Test Requirements
- Unit tests required: yes — test task retry logic

---

### Issue #4: Set up Ollama client with model management
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #1
**Blocks:** #8, #9, #10

#### Description
Create Ollama client wrapper with model loading/unloading, chat interface, and RAM monitoring.

#### Acceptance Criteria
- [ ] Can load/unload Ollama models via API
- [ ] Only one model loaded at a time
- [ ] chat() interface works for all models
- [ ] RAM usage tracked for watchdog

#### Technical Notes
- Create ollama_client.py with load_model(), unload_model(), chat()
- Use keep_alive=0 for unloading
- Track RSS via psutil

#### Test Requirements
- Unit tests required: yes — test model swap logic

---

### Issue #5: Create project state persistence layer
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #1
**Blocks:** #6

#### Description
Create project storage with brief.json, tasks.json, checkpoints.json, and marketing/ directory structure.

#### Acceptance Criteria
- [ ] Projects stored in projects/{slug}/ directory
- [ ] brief.json created from project brief
- [ ] tasks.json tracks all pipeline tasks
- [ ] checkpoints.json tracks approval status
- [ ] marketing/ directory created for each project

#### Technical Notes
- Create storage/ directory with project_manager.py
- Use pathlib for file operations
- JSON schema from PRD Section 8

#### Test Requirements
- Unit tests required: yes — test project creation and file writes

---

## Phase 2: Core Pipeline

### Issue #6: Implement task routing table and queue integration
**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** backend
**Depends on:** #2, #3, #5
**Blocks:** #8, #9, #10, #11

#### Description
Create deterministic task routing based on task_type. Integrate with Celery for async execution.

#### Acceptance Criteria
- [ ] Task routing maps task_type to correct model (qwen3, phi4-mini, smollm3, claude)
- [ ] Tasks enqueued to Celery with correct model_key
- [ ] Tasks batched by model_key to minimize swaps
- [ ] Task results stored in tasks.json

#### Technical Notes
- Create router.py with ROUTING_TABLE constant
- Tasks queue based on model_key for batch processing

#### Test Requirements
- Unit tests required: yes — test routing logic

---

### Issue #7: Build project API endpoints (create, get, list)
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #2, #5
**Blocks:** #14

#### Description
Create REST API endpoints for project management: POST /projects, GET /projects/{slug}, GET /projects.

#### Acceptance Criteria
- [ ] POST /projects creates new project from brief
- [ ] GET /projects/{slug} returns project status
- [ ] GET /projects lists all projects
- [ ] Projects persist to filesystem

#### Technical Notes
- Create routes/projects.py
- Use slugify for URL-friendly project names

#### Test Requirements
- Unit tests required: yes — test API endpoints

---

### Issue #8: Implement PRD generation with phi4-mini
**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** agent
**Depends on:** #4, #6
**Blocks:** #11

#### Description
Create Celery task that generates PRD from brief using phi4-mini model via Ollama.

#### Acceptance Criteria
- [ ] Task loads phi4-mini model
- [ ] Generates valid PRD.md from brief text
- [ ] PRD saved to projects/{slug}/PRD.md
- [ ] Task status updated in tasks.json

#### Technical Notes
- Create tasks/prd_task.py
- Use prompt from PRD requirements
- Output must match PRD structure

#### Test Requirements
- Integration tests required: yes — test PRD generation flow

---

### Issue #9: Implement code generation with qwen3:3b
**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** agent
**Depends on:** #4, #6
**Blocks:** #11

#### Description
Create Celery task that generates code from PRD using qwen3:3b model.

#### Acceptance Criteria
- [ ] Task loads qwen3:3b model
- [ ] Generates code matching PRD requirements
- [ ] Code saved to projects/{slug}/ directory
- [ ] Code committed to git

#### Technical Notes
- Create tasks/code_task.py
- Parse PRD for requirements
- Generate appropriate file structure

#### Test Requirements
- Integration tests required: yes — test code generation

---

### Issue #10: Implement code review with qwen3:3b
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** agent
**Depends on:** #9
**Blocks:** #11

#### Description
Create Celery task that reviews generated code using qwen3:3b model.

#### Acceptance Criteria
- [ ] Task loads qwen3:3b model
- [ ] Reviews all generated code files
- [ ] Flags bugs, style issues, security concerns
- [ ] Review output saved to projects/{slug}/logs/review.md

#### Technical Notes
- Create tasks/review_task.py
- Use code review prompt template

#### Test Requirements
- Integration tests required: yes — test review task

---

### Issue #11: Implement QA test generation with phi4-mini
**Type:** feature
**Priority:** P0
**Estimate:** 3 story points
**Labels:** agent
**Depends on:** #8, #9, #10
**Blocks:** #12

#### Description
Create Celery task that generates and runs tests using phi4-mini model.

#### Acceptance Criteria
- [ ] Task loads phi4-mini model
- [ ] Generates tests for each acceptance criterion
- [ ] Tests execute and pass
- [ ] Failed tests trigger code fix loop (max 3 retries)

#### Technical Notes
- Create tasks/qa_task.py
- Parse acceptance criteria from PRD
- Generate pytest-compatible tests

#### Test Requirements
- Integration tests required: yes — test generation and execution

---

## Phase 3: DevOps & Marketing

### Issue #12: Implement DevOps task (Dockerfile + CI workflow)
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** agent
**Depends on:** #11
**Blocks:** #13

#### Description
Create Celery task that generates Dockerfile and GitHub Actions CI workflow.

#### Acceptance Criteria
- [ ] Generates working Dockerfile for the project
- [ ] Generates .github/workflows/ci.yml with pytest and ruff
- [ ] Files committed to git
- [ ] CI workflow runs on PR

#### Technical Notes
- Create tasks/devops_task.py
- Use phi4-mini for generation

#### Test Requirements
- Integration tests required: yes — verify CI workflow syntax

---

### Issue #13: Implement approval checkpoint system
**Type:** feature
**Priority:** P0
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #12
**Blocks:** #14, #15

#### Description
Create approval checkpoint API with 3 gates: brief, deploy, marketing.

#### Acceptance Criteria
- [ ] GET /checkpoints returns all pending approvals
- [ ] POST /checkpoints/{slug}/{checkpoint} approves or rejects
- [ ] Pipeline pauses at each checkpoint
- [ ] Rejected checkpoint halts pipeline

#### Technical Notes
- Create routes/checkpoints.py
- Use checkpoints.json for state

#### Test Requirements
- Unit tests required: yes — test approval flow

---

### Issue #14: Build Next.js portal with project status
**Type:** feature
**Priority:** P1
**Estimate:** 3 story points
**Labels:** frontend
**Depends on:** #7, #13
**Blocks:** #16

#### Description
Create Next.js portal showing project list and individual project status.

#### Acceptance Criteria
- [ ] Homepage lists all projects with status
- [ ] Project page shows current pipeline stage
- [ ] Pending approvals displayed
- [ ] Approval buttons work

#### Technical Notes
- Use Next.js 14 with App Router
- Fetch data from /api/projects endpoint
- Use Tailwind CSS for styling

#### Test Requirements
- Unit tests required: yes — test React components
- E2E tests required: yes — test project flow

---

### Issue #15: Implement GitHub Actions deployment to production
**Type:** feature
**Priority:** P1
**Estimate:** 2 story points
**Labels:** infra
**Depends on:** #12, #13
**Blocks:** —

#### Description
Create GitHub Actions workflow that deploys to production server upon deploy approval.

#### Acceptance Criteria
- [ ] Workflow triggers on deploy approval
- [ ] Connects to production server via SSH
- [ ] Deploys latest code
- [ ] Deployment status reported back

#### Technical Notes
- Create .github/workflows/deploy.yml
- Requires server details from user (IP, SSH key, deploy script)

#### Test Requirements
- Integration tests required: yes — test deploy workflow (can use test server)

---

## Phase 4: Marketing & Polish

### Issue #16: Implement marketing content generation
**Type:** feature
**Priority:** P1
**Estimate:** 3 story points
**Labels:** agent
**Depends on:** #14
**Blocks:** —

#### Description
Create Celery tasks for generating proposals, emails, and social posts using smollm3:3b.

#### Acceptance Criteria
- [ ] Generates proposal.md with project overview
- [ ] Generates email_draft.md for client communication
- [ ] Generates social_post.md for marketing
- [ ] All saved to projects/{slug}/marketing/

#### Technical Notes
- Create tasks/marketing_task.py
- Use smollm3:3b for generation

#### Test Requirements
- Integration tests required: yes — test marketing generation

---

### Issue #17: RAM watchdog implementation
**Type:** feature
**Priority:** P1
**Estimate:** 1 story point
**Labels:** backend
**Depends on:** #4
**Blocks:** —

#### Description
Implement RAM watchdog that pauses queue at 17GB and resumes at 14GB.

#### Acceptance Criteria
- [ ] Monitors total process RSS
- [ ] Pauses Celery queue at 17GB threshold
- [ ] Resumes queue at 14GB threshold
- [ ] Status reflected in /health endpoint

#### Technical Notes
- Create services/watchdog.py
- Use psutil for RSS monitoring

#### Test Requirements
- Unit tests required: yes — test threshold logic

---

### Issue #18: Add opencode integration for chat interface
**Type:** feature
**Priority:** P2
**Estimate:** 2 story points
**Labels:** backend
**Depends on:** #6
**Blocks:** —

#### Description
Integrate opencode as the primary chat interface for receiving project briefs.

#### Acceptance Criteria
- [ ] opencode can receive plain-English messages
- [ ] Messages parsed and trigger project creation
- [ ] Response includes project status
- [ ] Checkpoint approvals routed through opencode

#### Technical Notes
- Create routes/chat.py
- Use opencode tool patterns for structured interaction

#### Test Requirements
- Integration tests required: yes — test chat flow

---

### Issue #19: Final integration testing and end-to-end validation
**Type:** test
**Priority:** P0
**Estimate:** 3 story points
**Labels:** test
**Depends on:** #15, #16, #17
**Blocks:** —

#### Description
Run full end-to-end test: brief → PRD → code → review → test → deploy → marketing.

#### Acceptance Criteria
- [ ] Complete pipeline runs without manual intervention
- [ ] All 3 checkpoints pause and resume correctly
- [ ] Code deployed to production
- [ ] Marketing content generated

#### Test Requirements
- E2E tests required: yes — full pipeline test

---

## Summary

| Phase | Issues | Total Points |
|-------|--------|--------------|
| Phase 1: Foundation | #1-#5 | 11 |
| Phase 2: Core Pipeline | #6-#11 | 15 |
| Phase 3: DevOps & Marketing | #12-#15 | 9 |
| Phase 4: Polish | #16-#19 | 9 |

| Priority | Count |
|----------|-------|
| P0 | 15 |
| P1 | 3 |
| P2 | 1 |

**Total Issues:** 19
**Total Estimated Points:** 44

---

## Execution Order

```
Phase 1 (Foundation):   #1 → #2, #3, #4, #5
Phase 2 (Core):        #6, #7 → #8, #9, #10 → #11
Phase 3 (DevOps):      #12 → #13 → #14, #15
Phase 4 (Polish):      #16, #17, #18 → #19
```
