---
phase: 1
slug: foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-19
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | none — Wave 0 installs |
| **Quick run command** | `pytest tests/ -x -q` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x -q`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 1-01-01 | 01 | 0 | ORCH-01 | unit | `pytest tests/test_routing.py -x -q` | ❌ W0 | ⬜ pending |
| 1-01-02 | 01 | 1 | ORCH-01 | integration | `pytest tests/test_chat.py -x -q` | ❌ W0 | ⬜ pending |
| 1-01-03 | 01 | 1 | ORCH-02 | unit | `pytest tests/test_routing.py -x -q` | ❌ W0 | ⬜ pending |
| 1-01-04 | 01 | 1 | ORCH-03 | integration | `pytest tests/test_health.py -x -q` | ❌ W0 | ⬜ pending |
| 1-01-05 | 01 | 1 | ORCH-04 | unit | `pytest tests/test_config.py -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — shared fixtures (mock Anthropic client, test env vars)
- [ ] `tests/test_routing.py` — stubs for ORCH-01 (tool_use routing), ORCH-02 (deterministic table)
- [ ] `tests/test_chat.py` — stubs for ORCH-01 (POST /chat endpoint)
- [ ] `tests/test_health.py` — stubs for ORCH-03 (GET /health endpoint)
- [ ] `tests/test_config.py` — stubs for ORCH-04 (startup validation, missing .env)
- [ ] `pytest` — install via requirements-dev.txt or pyproject.toml

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Server refuses to start if .env absent | ORCH-04 | Process startup behavior; hard to automate in unit context | Remove .env, run `uvicorn app.main:app`; confirm non-zero exit and error message |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
