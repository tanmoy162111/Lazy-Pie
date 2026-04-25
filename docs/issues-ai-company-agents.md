# Issues: AI Company Run by Agents

---

## Issue #1: Project Foundation & Infrastructure Setup
**Type:** chore
**Priority:** P0
**Estimate:** 5
**Labels:** infra, test
**Depends on:** -
**Blocks:** #2, #3, #4

### Description
Set up the project structure, Python environment, dependencies, and folder hierarchy for the 50-agent company system.

### Acceptance Criteria
- [ ] Project folder structure created (/agents, /departments, /services, /tools)
- [ ] Python environment with langgraph, langchain, ollama, obsidian dependencies
- [ ] Database setup with SQLite for structured data
- [ ] Environment configuration template (.env.example)
- [ ] Logging configuration

### Technical Notes
- Use pip/poetry for dependency management
- SQLite for: agents, departments, projects, proposals, skills tables
- Create .env with OLLAMA_BASE_URL, optional OPENAI_API_KEY

### Test Requirements
- Unit tests required: no
- Integration tests required: no
- E2E tests required: no

---

## Issue #2: Database Schema & Data Models
**Type:** feature
**Priority:** P0
**Estimate:** 3
**Labels:** database, backend
**Depends on:** #1
**Blocks:** #5, #6

### Description
Create SQLite database schema for agents, departments, projects, proposals, skills, and learning_logs tables.

### Acceptance Criteria
- [ ] agents table with all required fields
- [ ] departments table with hierarchy support
- [ ] projects table for discovered freelance projects
- [ ] proposals table for proposal management
- [ ] skills table for Skillshop
- [ ] learning_logs table for self-learning

### Technical Notes
- agents: id, name, role, department_id, manager_id, skills (JSON), model_preference, status
- departments: id, name, head_id, parent_department_id
- projects: id, title, platform, url, budget, status, discovered_at
- proposals: id, project_id, content, status, submitted_at
- skills: id, name, description, acquired_by, created_at
- learning_logs: id, agent_id, feedback, improvement, timestamp

### Test Requirements
- Unit tests required: yes — test CRUD operations for each table
- Integration tests required: no
- E2E tests required: no

---

## Issue #3: Obsidian Integration Service
**Type:** feature
**Priority:** P0
**Estimate:** 3
**Labels:** backend
**Depends on:** #1
**Blocks:** #7

### Description
Create Obsidian vault integration for company memory, allowing all agents to read/write knowledge.

### Acceptance Criteria
- [ ] Obsidian vault path configuration
- [ ] Create/note function for agents
- [ ] Query/search function for agents
- [ ] Link related notes
- [ ] Company structure note template

### Technical Notes
- Use obsidipy or direct file operations
- Store vault path in environment
- Support semantic search via nomic-embed-text

### Test Requirements
- Unit tests required: yes — test create, read, search operations
- Integration tests required: no
- E2E tests required: no

---

## Issue #4: Model Router Service
**Type:** feature
**Priority:** P0
**Estimate:** 3
**Labels:** backend
**Depends on:** #1
**Blocks:** #8

### Description
Create model routing service to select appropriate model based on task complexity.

### Acceptance Criteria
- [ ] Router recognizes task type (reasoning, code, quick, embedding)
- [ ] Local model integration (phi4-mini, smollm2, gemma4, qwen2.5-coder)
- [ ] Cloud fallback for complex reasoning
- [ ] Embedding model (nomic-embed-text)

### Technical Notes
- phi4-mini: quick tasks, short completion
- smollm2: simple tasks
- gemma4:e2b: complex reasoning, strategy
- qwen2.5-coder:7b: code generation
- nomic-embed-text: embeddings

### Test Requirements
- Unit tests required: yes — test routing logic
- Integration tests required: no
- E2E tests required: no

---

## Issue #5: CEO Agent & Board Communication
**Type:** feature
**Priority:** P0
**Estimate:** 5
**Labels:** agent
**Depends on:** #2, #3, #4
**Blocks:** #9, #10

### Description
Implement the CEO agent that receives board directives and distributes to C-suite.

### Acceptance Criteria
- [ ] CEO agent receives vision from Board
- [ ] Parses directives into actionable tasks
- [ ] Distributes to CTO/CFO/CRO
- [ ] Aggregates reports from C-suite
- [ ] Board notification system

### Technical Notes
- Create CEO as LangGraph agent
- Use hierarchical cluster approach
- Message queue for directive distribution

### Test Requirements
- Unit tests required: yes — test directive parsing
- Integration tests required: yes — test CEO→C-suite flow
- E2E tests required: no

---

## Issue #6: C-Suite Agents (CTO/CFO/CRO)
**Type:** feature
**Priority:** P0
**Estimate:** 5
**Labels:** agent
**Depends on:** #5
**Blocks:** #11, #12, #13

### Description
Implement the three C-suite agents (CTO, CFO, CRO) that report to CEO and manage departments.

### Acceptance Criteria
- [ ] CTO agent for Engineering, Product departments
- [ ] CFO agent for Finance, Operations departments
- [ ] CRO agent for Sales, Marketing departments
- [ ] Report aggregation to CEO
- [ ] Department task distribution

### Technical Notes
- Create CTO, CFO, CRO as LangGraph agents
- Each manages their department hierarchy
- Aggregate reports to CEO

### Test Requirements
- Unit tests required: yes — test report generation
- Integration tests required: yes — test C-suite→departments flow
- E2E tests required: no

---

## Issue #7: Engineering Department Agents
**Type:** feature
**Priority:** P0
**Estimate:** 5
**Labels:** agent
**Depends on:** #6
**Blocks:** #14

### Description
Implement Engineering department with 20 agents: Frontend, Backend, DevOps, QA, Security, Mobile teams.

### Acceptance Criteria
- [ ] Engineering Director
- [ ] Frontend team (Lead + Senior + Mid + Junior)
- [ ] Backend team (Lead + Senior + Mid + Junior)
- [ ] DevOps team (Lead + Senior)
- [ ] QA team (Lead + Senior)
- [ ] Security team (Lead)
- [ ] Mobile team (Lead + Senior)

### Technical Notes
- Use department subgraph
- 20 total engineering agents
- Follow hierarchical reporting

### Test Requirements
- Unit tests required: yes — test agent roles
- Integration tests required: yes — test inter-team communication
- E2E tests required: no

---

## Issue #8: Sales & Marketing Department Agents
**Type:** feature
**Priority:** P0
**Estimate:** 5
**Labels:** agent
**Depends on:** #6
**Blocks:** #15

### Description
Implement Sales and Marketing departments with 10 agents for business development.

### Acceptance Criteria
- [ ] Sales Director
- [ ] BD team (Lead + 2 Seniors)
- [ ] Account Management (Lead + Senior)
- [ ] SalesOps (Lead)
- [ ] Marketing Director
- [ ] Content team (Lead + Senior)
- [ ] Growth team (Lead)
- [ ] Brand team (Lead)

### Technical Notes
- 10 total agents
- Focus on freelance platform discovery

### Test Requirements
- Unit tests required: yes — test agent roles
- Integration tests required: yes — test lead generation flow
- E2E tests required: no

---

## Issue #9: Operations & Product Department Agents
**Type:** feature
**Priority:** P0
**Estimate:** 3
**Labels:** agent
**Depends on:** #6
**Blocks:** #16

### Description
Implement Operations and Product departments with 10 agents.

### Acceptance Criteria
- [ ] Operations Director
- [ ] PM team (Lead + Senior)
- [ ] HR team (Lead + Senior)
- [ ] Finance team (Lead + Senior)
- [ ] Legal team (Lead)
- [ ] Product Director
- [ ] Design team (Lead + Senior)
- [ ] Research team (Lead)
- [ ] Analytics team (Lead)

### Technical Notes
- 10 total agents
- Support operations for company

### Test Requirements
- Unit tests required: yes — test agent roles
- Integration tests required: no
- E2E tests required: no

---

## Issue #10: Upwork/Freelancer Discovery Agent
**Type:** feature
**Priority:** P0
**Estimate:** 5
**Labels:** agent
**Depends on:** #8
**Blocks:** #17

### Description
Implement agent that scans Upwork/Freelancer.com for relevant projects.

### Acceptance Criteria
- [ ] Upwork project discovery
- [ ] Freelancer.com project discovery
- [ ] Relevance filtering
- [ ] Project categorization
- [ ] Database storage of discovered projects

### Technical Notes
- Respect platform rate limits
- Use official APIs where available
- Filter by tech stack keywords

### Test Requirements
- Unit tests required: yes — test filtering logic
- Integration tests required: yes — test platform connection
- E2E tests required: no

---

## Issue #11: Proposal Writing Agent
**Type:** feature
**Priority:** P0
**Estimate:** 5
**Labels:** agent
**Depends on:** #10
**Blocks:** #18

### Description
Implement agent that writes compelling proposals for discovered projects.

### Acceptance Criteria
- [ ] Proposal generation from project requirements
- [ ] Custom proposal per project
- [ ] Budget estimation
- [ ] Timeline proposal
- [ ] Quality check before submission

### Technical Notes
- Use qwen2.5-coder:7b for technical sections
- Include relevant past work references

### Test Requirements
- Unit tests required: yes — test proposal generation
- Integration tests required: yes — test end-to-end proposal flow
- E2E tests required: no

---

## Issue #12: Board Notification System
**Type:** feature
**Priority:** P0
**Estimate:** 3
**Labels:** backend, agent
**Depends on:** #11
**Blocks:** #19

### Description
Implement notification system for Board approval before proposal submission.

### Acceptance Criteria
- [ ] Pending proposal list
- [ ] Board notification (console/email)
- [ ] Approval workflow
- [ ] Submission trigger

### Technical Notes
- Board receives notification
- Board approves before submission
- Track approval status

### Test Requirements
- Unit tests required: yes — test approval logic
- Integration tests required: no
- E2E tests required: no

---

## Issue #13: Skillshop System
**Type:** feature
**Priority:** P1
**Estimate:** 5
**Labels:** agent
**Depends on:** #7, #8, #9
**Blocks:** #20

### Description
Implement Skillshop allowing agents to acquire and develop new skills.

### Acceptance Criteria
- [ ] Skill marketplace
- [ ] Skill installation workflow
- [ ] Hierarchy approval for new skills
- [ ] Skill catalog in Obsidian

### Technical Notes
- Agents can request new skills
- Manager approves skill installation
- Skills stored in database

### Test Requirements
- Unit tests required: yes — test skill acquisition
- Integration tests required: no
- E2E tests required: no

---

## Issue #14: Self-Learning System
**Type:** feature
**Priority:** P1
**Estimate:** 5
**Labels:** agent
**Depends on:** #12
**Blocks:** #21

### Description
Implement self-learning system where agents improve over time.

### Acceptance Criteria
- [ ] Feedback collection
- [ ] Performance tracking
- [ ] Improvement suggestions
- [ ] Checkpoint persistence

### Technical Notes
- LangGraph checkpointing for state
- Learning logs in database
- Feedback from board/performance

### Test Requirements
- Unit tests required: yes — test learning log
- Integration tests required: no
- E2E tests required: no

---

## Issue #15: Inter-Agent Communication Protocol
**Type:** feature
**Priority:** P0
**Estimate:** 3
**Labels:** backend
**Depends on:** #5, #6
**Blocks:** #16, #17

### Description
Implement communication protocol for agents to talk to each other.

### Acceptance Criteria
- [ ] Message format specification
- [ ] Inter-department messaging
- [ ] Message logging
- [ ] Error handling

### Technical Notes
- Shared state for messaging
- Structured message format
- Log all communications

### Test Requirements
- Unit tests required: yes — test message formatting
- Integration tests required: yes — test cross-department
- E2E tests required: no

---

## Issue #16: Engineering Build Capability
**Type:** feature
**Priority:** P0
**Estimate:** 5
**Labels:** agent
**Depends on:** #7
**Blocks:** #22

### Description
Verify Engineering agents can build a basic product end-to-end.

### Acceptance Criteria
- [ ] Frontend agent generates UI
- [ ] Backend agent creates API
- [ ] DevOps agent deploys
- [ ] QA agent tests

### Technical Notes
- Full build pipeline test
- Real product generation

### Test Requirements
- Unit tests required: no
- Integration tests required: yes — test full build flow
- E2E tests required: yes — test product output

---

## Issue #17: Proposal Win Rate Tracking
**Type:** feature
**Priority:** P1
**Estimate:** 2
**Labels:** backend
**Depends on:** #11
**Blocks:** #23

### Description
Track proposal win rate and collect feedback.

### Acceptance Criteria
- [ ] Win rate calculation
- [ ] Feedback collection
- [ ] Performance metrics
- [ ] Dashboard in Obsidian

### Technical Notes
- Track submitted vs. won
- Store feedback for learning

### Test Requirements
- Unit tests required: yes — test metrics
- Integration tests required: no
- E2E tests required: no

---

## Issue #18: System Integration Testing
**Type:** test
**Priority:** P0
**Estimate:** 3
**Labels:** test
**Depends on:** #15, #16, #17
**Blocks:** #24

### Description
Run full system integration tests across all components.

### Acceptance Criteria
- [ ] All 50 agents operational
- [ ] End-to-end proposal workflow
- [ ] Communication verified
- [ ] Performance acceptable

### Technical Notes
- Full workflow test
- Performance benchmarking

### Test Requirements
- Unit tests required: no
- Integration tests required: yes — full system test
- E2E tests required: yes — complete company workflow

---

## Issue #19: Documentation & Runbook
**Type:** docs
**Priority:** P1
**Estimate:** 2
**Labels:** docs
**Depends on:** #18
**Blocks:** -

### Description
Create documentation and runbook for operating the company.

### Acceptance Criteria
- [ ] Quick start guide
- [ ] Agent operations manual
- [ ] Troubleshooting guide
- [ ] Obsidian documentation

### Technical Notes
- Document all systems
- Include runbook

### Test Requirements
- Unit tests required: no
- Integration tests required: no
- E2E tests required: no

---

## Issue #20: Production Deployment Setup
**Type:** chore
**Priority:** P1
**Estimate:** 3
**Labels:** infra
**Depends on:** #19
**Blocks:** -

### Description
Set up production-ready deployment for the company.

### Acceptance Criteria
- [ ] Docker containerization
- [ ] Environment configuration
- [ ] Monitoring setup
- [ ] Backup strategy

### Technical Notes
- Docker for all services
- Health checks
- Logging

### Test Requirements
- Unit tests required: no
- Integration tests required: yes — test deployment
- E2E tests required: no

---

# Execution Order

```
Phase 1 (Foundation):   #1, #2, #3, #4
Phase 2 (Core):         #5, #6 (requires #1-4)
Phase 3 (Departments):   #7, #8, #9 (requires #5, #6)
Phase 4 (Business):    #10, #11, #12 (requires #7-9)
Phase 5 (Intelligence): #13, #14 (requires #7-9)
Phase 6 (Integration):  #15, #16, #17 (requires #10-14)
Phase 7 (Polish):     #18, #19, #20
```

# Summary

| Metric | Value |
|---|---|
| Total issues | 20 |
| P0 issues (blockers) | 14 |
| P1 issues | 6 |
| P2 issues | 0 |
| Total phases | 7 |
| Total estimated points | 69 |