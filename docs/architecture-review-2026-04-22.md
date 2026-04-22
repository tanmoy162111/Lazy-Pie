# Architecture Review: Solo AI Company v2.0

**Date:** 2026-04-22
**Type:** Greenfield Project — Pre-implementation

---

## 1. Scope

**Codebase Status:** Greenfield (no source code written yet)

- **Languages:** N/A — no source files exist
- **What was analyzed:** Existing documentation (CLAUDE.md, PRD, issues)
- **Tools run:** None (no source code to analyze)

This is a greenfield project. The architecture is being defined before any implementation.

---

## 2. Summary

The Solo AI Company v2.0 architecture is well-specified in the PRD with:
- Clear model routing table (qwen3:3b, phi4-mini, smollm3:3b, Claude API)
- Proper separation: FastAPI (orchestrator), Celery (tasks), Redis (broker), Next.js (portal)
- 3 approval checkpoints defined
- RAM constraints respected (17GB pause, 14GB resume)

**Key architectural decisions already made in PRD:**
- Task-typed routing (Option C from Shannon analysis)
- Hybrid opencode + Claude API for orchestration
- Single model at a time for RAM budget

**No refactoring needed at this stage** — the architecture is defined in the PRD and ready for implementation.

---

## 3. Findings

Since this is greenfield, there are no CRITICAL/HIGH/MEDIUM/LOW findings in existing code.

### Pre-implementation Architectural Recommendations

| Severity | Issue | Description |
|----------|-------|-------------|
| MEDIUM | Model routing validation | The routing table maps task_type to model_key — ensure this is validated at startup |
| MEDIUM | Checkpoint state machine | The 3 checkpoints (brief, deploy, marketing) need clear state transitions to prevent invalid flows |
| LOW | Ollama connection retry | Add retry logic for Ollama API calls beyond task retries |

---

## 4. Proposed Refactors

None — greenfield project. The architecture is defined in `docs/prd-solo-ai-company-v2.md`.

---

## 5. Top 3 Recommended Actions

Since no architectural issues exist in code:

1. **Proceed to /gsd** — Generate the spec from the approved issues
2. **Start Phase 1 implementation** — Docker Compose stack (#1)
3. **Validate Ollama models available** — Pull qwen3:3b, phi4-mini, smollm3:3b before Phase 2

---

**Conclusion:** Architecture is sound. Ready to proceed with /gsd spec generation and implementation.
