# Execution Plan: AI Company Run by Agents
**Date:** 2026-04-24
**Version:** 1.0

---

## Overview

This execution plan covers 20 issues across 7 phases. The total estimated effort is 69 story points.

**Key Principles:**
- Tests before implementation (/tdd mandatory)
- Parallel execution where dependencies allow
- Integration checkpoints between phases
- Rollback strategy for each phase

---

## Phase 1: Foundation (Issues #1-4)

**Goal:** Set up infrastructure, database, Obsidian, and model routing

### Issue #1: Project Foundation & Infrastructure Setup
- **Estimate:** 5 points
- **Files to create:**
  - `pyproject.toml` with dependencies
  - `config/settings.py`
  - `config/agents.yaml`
  - Folder hierarchy (`agents/`, `departments/`, `services/`, `tools/`, `db/`, `tests/`)
- **Test strategy:** No unit tests needed (chore)
- **Dependencies:** None
- **Execution order:** First
- **Parallel:** None (blocking)

### Issue #2: Database Schema & Data Models
- **Estimate:** 3 points
- **Files to create:**
  - `db/schema.py` (SQLAlchemy models)
  - `db/__init__.py`
- **Test strategy:** Unit tests for CRUD operations
- **Dependencies:** #1
- **Parallel:** Can start after #1 completes

### Issue #3: Obsidian Integration Service
- **Estimate:** 3 points
- **Files to create:**
  - `services/obsidian_service.py`
  - `services/__init__.py`
- **Test strategy:** Unit tests for create, read, search operations
- **Dependencies:** #1
- **Parallel:** Can run with #2, #4

### Issue #4: Model Router Service
- **Estimate:** 3 points
- **Files to create:**
  - `services/model_router.py`
- **Test strategy:** Unit tests for routing logic
- **Dependencies:** #1
- **Parallel:** Can run with #2, #3

---

## Phase 2: Core Leadership (Issues #5-6)

**Goal:** Implement CEO and C-Suite agents

### Issue #5: CEO Agent & Board Communication
- **Estimate:** 5 points
- **Files to create:**
  - `agents/base.py` (BaseAgent)
  - `agents/ceo.py`
- **Test strategy:** Unit tests for directive parsing, integration tests for CEO→C-suite
- **Dependencies:** #2, #3, #4
- **Checkpoint:** Verify CEO can receive and distribute directives

### Issue #6: C-Suite Agents (CTO/CFO/CRO)
- **Estimate:** 5 points
- **Files to create:**
  - `agents/c_suite/cto.py`
  - `agents/c_suite/cfo.py`
  - `agents/c_suite/cro.py`
- **Test strategy:** Unit tests for report generation, integration tests
- **Dependencies:** #5
- **Parallel:** None (sequential after CEO)

---

## Phase 3: Departments (Issues #7-9)

**Goal:** Implement all 45 department agents (15 agents in this phase to start)

### Issue #7: Engineering Department Agents
- **Estimate:** 5 points
- **Files to create:**
  - `agents/engineering/director.py`
  - Sub-team agents (Frontend lead/senior, Backend lead/senior, DevOps, QA, Security, Mobile leads)
- **Test strategy:** Unit tests, integration tests for inter-team communication
- **Dependencies:** #6
- **Parallel:** None

### Issue #8: Sales & Marketing Department Agents
- **Estimate:** 5 points
- **Files to create:**
  - `agents/sales/` team
  - `agents/marketing/` team
- **Test strategy:** Unit tests, integration tests for lead generation
- **Dependencies:** #6
- **Parallel:** Can run with #7

### Issue #9: Operations & Product Department Agents
- **Estimate:** 3 points
- **Files to create:**
  - `agents/operations/` team
  - `agents/product/` team
- **Test strategy:** Unit tests
- **Dependencies:** #6
- **Parallel:** Can run with #7, #8

---

## Phase 4: Business Capabilities (Issues #10-12)

**Goal:** Implement project discovery and proposal workflow

### Issue #10: Upwork/Freelancer Discovery Agent
- **Estimate:** 5 points
- **Files to create:**
  - `tools/upwork_scraper.py`
  - `tools/freelancer_scraper.py`
- **Test strategy:** Unit tests for filtering, integration tests for platform connection
- **Dependencies:** #8
- **Parallel:** None

### Issue #11: Proposal Writing Agent
- **Estimate:** 5 points
- **Files to create:**
  - `tools/proposal_generator.py`
- **Test strategy:** Unit tests, integration tests
- **Dependencies:** #10
- **Parallel:** None (sequential)

### Issue #12: Board Notification System
- **Estimate:** 3 points
- **Files to create:**
  - `services/notification_service.py`
- **Test strategy:** Unit tests for approval logic
- **Dependencies:** #11
- **Parallel:** None (sequential)

---

## Phase 5: Intelligence (Issues #13-14)

**Goal:** Self-learning and skill acquisition

### Issue #13: Skillshop System
- **Estimate:** 5 points
- **Files to create:**
  - `services/skillshop.py`
- **Test strategy:** Unit tests
- **Dependencies:** #7, #8, #9
- **Parallel:** None

### Issue #14: Self-Learning System
- **Estimate:** 5 points
- **Files to create:**
  - `services/self_learning.py`
- **Test strategy:** Unit tests
- **Dependencies:** #12
- **Parallel:** None

---

## Phase 6: Integration (Issues #15-17)

**Goal:** Communication protocol and full workflow testing

### Issue #15: Inter-Agent Communication Protocol
- **Estimate:** 3 points
- **Files to create:**
  - `messages/protocol.py`
  - `services/communication.py`
- **Test strategy:** Unit tests, integration tests
- **Dependencies:** #5, #6
- **Parallel:** None

### Issue #16: Engineering Build Capability
- **Estimate:** 5 points
- **Test strategy:** Integration + E2E tests
- **Dependencies:** #7
- **Parallel:** None

### Issue #17: Proposal Win Rate Tracking
- **Estimate:** 2 points
- **Files to create:**
  - `services/analytics.py`
- **Test strategy:** Unit tests
- **Dependencies:** #11
- **Parallel:** None

---

## Phase 7: Polish (Issues #18-20)

**Goal:** Documentation and deployment

### Issue #18: System Integration Testing
- **Estimate:** 3 points
- **Test strategy:** Full system tests
- **Dependencies:** #15, #16, #17

### Issue #19: Documentation & Runbook
- **Estimate:** 2 points
- **Output:** Docs in Obsidian format

### Issue #20: Production Deployment Setup
- **Estimate:** 3 points
- **Files to create:**
  - `Dockerfile`
  - `docker-compose.yml`

---

## Parallelization Opportunities

The following issues have **no shared dependencies** and can run in parallel:

| Group | Issues |
|-------|--------|
| Foundation | #2, #3, #4 (all depend on #1) |
| Departments | #7, #8, #9 (all depend on #6) |
| Intelligence | #13 (depends on #7-9) |

**Recommendation:** After CEO (#5) and C-Suite (#6), run Engineering (#7), Sales/Marketing (#8), and Operations/Product (#9) in parallel using git-worktrees.

---

## Test Strategy by Phase

| Phase | Unit Tests | Integration Tests | E2E Tests |
|-------|------------|-------------------|-----------|
| 1: Foundation | Yes (#2, #3, #4) | No | No |
| 2: Core | Yes (#5, #6) | Yes (#5→C-suite) | No |
| 3: Departments | Yes (all) | Yes (#7, #8) | No |
| 4: Business | Yes (all) | Yes (#10, #11) | No |
| 5: Intelligence | Yes (#13, #14) | No | No |
| 6: Integration | Yes (#15, #17) | Yes (#16) | Yes (#16, #18) |
| 7: Polish | No | Yes (#20) | No |

---

## Rollback Strategy

| Phase | Rollback Action |
|-------|----------------|
| 1: Foundation | Delete created folders, reset environment |
| 2: Core | Delete agent files, reset DB schema |
| 3: Departments | Delete department agents selectively |
| 4: Business | Disable scrapers, clear pending proposals |
| 5: Intelligence | Disable skillshop, clear learning logs |
| 6: Integration | Reset communication protocol |
| 7: Polish | Keep tests and docs |

---

## Execution Summary

| Metric | Value |
|--------|-------|
| Total issues | 20 |
| Total points | 69 |
| Parallelizable | 8 issues |
| Sequential | 12 issues |
| Estimated phases | 7 |

---

## Plan Approved

**Status:** Approved for execution
**Date:** 2026-04-24