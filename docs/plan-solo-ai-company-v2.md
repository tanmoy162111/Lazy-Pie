# Execution Plan: Solo AI Software Company v2.0

**Date:** 2026-04-22
**Based on:** PRD v2.0, 19 Issues, Deep Research

---

## 1. Execution Strategy

### Parallel Workstreams

Given the dependency graph in the issues, we can parallelize:

| Phase | Can Run In Parallel | Dependencies |
|-------|---------------------|--------------|
| Phase 1 | All 5 issues | Sequential (#1 first) |
| Phase 2 | #6, #7 parallel | Both depend on Phase 1 |
| Phase 3 | #8, #9, #10 parallel | All depend on #6 |
| Phase 4 | #12, #14 parallel | #13 blocks both |
| Phase 5 | #16, #17, #18 parallel | All depend on earlier phases |

### Test Strategy

- **Unit tests:** Every backend module (config, models, router)
- **Integration tests:** Celery tasks, Ollama client, project storage
- **E2E tests:** Full pipeline (brief → deploy)
- **Manual verification:** Checkpoints, portal UI

### Rollback Strategy

- Each issue modifies isolated files
- Git commits after each issue
- Failed tasks: Celery retries 3x, then marks failed
- Pipeline can resume from checkpoint on failure

---

## 2. Issue Execution Order

### Phase 1: Foundation & Infrastructure (Week 1)

| Issue | Title | Estimate | Test Strategy | Parallel With |
|-------|-------|----------|---------------|---------------|
| #1 | Docker Compose stack | 3pt | Manual: docker compose up -d | — |
| #2 | FastAPI backend + health | 2pt | Unit: test health endpoint | #3, #4, #5 |
| #3 | Celery + Redis | 2pt | Integration: task execution | #2, #4, #5 |
| #4 | Ollama client | 2pt | Unit: model swap logic | #2, #3, #5 |
| #5 | Project storage | 2pt | Unit: file operations | #2, #3, #4 |

**Phase 1 checkpoint:** All 5 services running, health endpoint returns data

### Phase 2: Core Pipeline (Week 2)

| Issue | Title | Estimate | Test Strategy | Parallel With |
|-------|-------|----------|---------------|---------------|
| #6 | Task routing | 3pt | Unit: routing table | #7 |
| #7 | Project API | 2pt | Unit: API endpoints | #6 |
| #8 | PRD generation | 3pt | Integration: PRD output | #9, #10 |
| #9 | Code generation | 3pt | Integration: code output | #8, #10 |
| #10 | Code review | 2pt | Integration: review output | #8, #9 |
| #11 | QA tests | 3pt | Integration: test execution | #8, #9, #10 |

**Phase 2 checkpoint:** Brief → PRD → Code → Review → Tests runs end-to-end

### Phase 3: DevOps & Marketing (Week 3)

| Issue | Title | Estimate | Test Strategy | Parallel With |
|-------|-------|----------|---------------|---------------|
| #12 | DevOps (CI) | 2pt | Integration: CI workflow | #14 |
| #13 | Checkpoints | 2pt | Unit: approval flow | — |
| #14 | Next.js portal | 3pt | E2E: UI flow | #12 |
| #15 | Deploy CD | 2pt | Manual: deploy test | — |

**Phase 3 checkpoint:** CI passes, portal shows status, deploy works

### Phase 4: Polish (Week 4)

| Issue | Title | Estimate | Test Strategy | Parallel With |
|-------|-------|----------|---------------|---------------|
| #16 | Marketing | 3pt | Integration: content output | #17, #18 |
| #17 | RAM watchdog | 1pt | Unit: threshold logic | #16, #18 |
| #18 | opencode integration | 2pt | Integration: chat flow | #16, #17 |
| #19 | E2E testing | 3pt | E2E: full pipeline | — |

---

## 3. Implementation Notes

### Issue #1: Docker Compose Stack
- Use official images with pinned versions
- Celery worker: `--concurrency=2`
- Health checks on all services
- Network: `solo-ai-network`

### Issue #2: FastAPI Backend
- Pydantic settings from .env
- CORS for localhost:3000
- Structured logging

### Issue #3: Celery + Redis
- Redis as broker + result backend
- Task base class with retry (max_retries=3)
- Exponential backoff

### Issue #4: Ollama Client
- Track active model
- Swap on task_type change
- Keep alive = 0 for unload

### Issue #5: Project Storage
- Create `projects/{slug}/` structure
- JSON schemas from PRD
- Atomic writes

### Issue #6: Task Routing
- ROUTING_TABLE constant
- Celery queues by model_key
- Batch tasks by model for swap minimization

### Issue #7: Project API
- POST /projects → create project
- GET /projects → list
- GET /projects/{slug} → detail
- Slugify titles for URLs

### Issue #8-11: Agent Tasks
- Load model → execute → save output
- Update tasks.json on completion
- Check checkpoint status before proceeding
- Add iteration caps (max 5 per task)

### Issue #12: DevOps
- Generate Dockerfile (language-specific)
- Generate .github/workflows/ci.yml
- Include pytest + ruff

### Issue #13: Checkpoints
- 3 checkpoints: brief, deploy, marketing
- GET /checkpoints → all pending
- POST /checkpoints/{slug}/{checkpoint} → approve/reject

### Issue #14: Next.js Portal
- App Router structure
- Tailwind CSS
- Fetch from /api/projects

### Issue #15: Deploy
- SSH to production server
- Pull latest code
- Run docker compose up
- Report status back

### Issue #16: Marketing
- Generate proposal.md
- Generate email_draft.md
- Generate social_post.md

### Issue #17: RAM Watchdog
- Monitor RSS via psutil
- Pause at 17GB, resume at 14GB
- Integrate with Celery control

### Issue #18: opencode Integration
- Chat interface receives messages
- Parse intent, create project
- Return status updates

### Issue #19: E2E Testing
- Full pipeline test
- Verify all checkpoints work
- Measure end-to-end time

---

## 4. Integration Checkpoints

| Checkpoint | Trigger | Condition | Next Action |
|------------|---------|-----------|-------------|
| #1 | After #5 | All services running | User confirms |
| #2 | After #11 | Tests passing | Code review approval |
| #3 | After #13 | Brief approved | Auto-trigger PRD |
| #4 | After #13 | PRD ready | Auto-trigger code |
| #5 | After #11 | Code ready | Request deploy approval |
| #6 | After #15 | Deployed | Request marketing approval |
| #7 | After #16 | Marketing ready | Pipeline complete |

---

## 5. Risk Mitigations (From Deep Research)

| Risk | Mitigation |
|------|------------|
| Infinite loops | Iteration caps (max 5), repetition detection |
| Context pollution | Orchestrator NEVER executes code |
| Silent degradation | Output validation at each stage |
| Cascade failure | Circuit breaker per task type |
| RAM overflow | Watchdog pauses at 17GB |
| Model unavailable | Fallback to smollm3:3b |

---

## 6. Success Criteria

- [ ] Phase 1: 5 services running, health endpoint works
- [ ] Phase 2: Full pipeline (brief → code → tests) automated
- [ ] Phase 3: CI passes, portal shows status, deploy works
- [ ] Phase 4: Marketing generated, E2E passes
- [ ] End-to-end time: < 60 minutes per project

---

**Ready to execute?** (y/n)
