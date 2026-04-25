# Spec: AI Company Run by Agents
**Date:** 2026-04-24
**Version:** 1.0

---

## Architecture Diagram

```
                                    ┌─────────────────┐
                                    │    BOARD        │
                                    │  (You - Human)  │
                                    └────────┬────────┘
                                             │
                                             ▼
                                    ┌─────────────────┐
                                    │      CEO        │
                                    │  (LangGraph)    │
                                    └────────┬────────┘
                              ┌──────────────┴──────────────┐
                              │                             │
                              ▼                             ▼
                    ┌─────────────────┐          ┌─────────────────┐
                    │      CTO        │          │      CRO       │
                    │  (Engineering) │          │  (Sales/Mktg)  │
                    └────────┬────────┘          └────────┬────────┘
                             │                             │
              ┌──────────────┼──────────────┐             │
              │              │              │             │
              ▼              ▼              ▼             ▼
      ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
      │ Engineering │ │   Product   │ │   Ops       │
      │ Department  │ │ Department  │ │ Department  │
      └──────────────┘ └──────────────┘ └──────────────┘
              │                             │
              ▼                             ▼
      ┌─────────────────────┐   ┌─────────────────────┐
      │ - Frontend (4)       │   │ - Sales (5)          │
      │ - Backend (4)        │   │ - Marketing (3)      │
      │ - DevOps (2)         │   │ - BD (3)             │
      │ - QA (2)             │   │ - Operations (4)     │
      │ - Security (1)       │   │ - Product (3)       │
      │ - Mobile (2)         │   │ - Finance (2)        │
      └─────────────────────┘   └─────────────────────┘

      TOTAL: 50 AGENTS

      ┌─────────────────────────────────────────┐
      │           SHARED SERVICES               │
      │  ┌──────────┐  ┌──────────┐           │
      │  │ Obsidian │  │  Model   │           │
      │  │  Vault   │  │  Router  │           │
      │  └──────────┘  └──────────┘           │
      │  ┌──────────┐  ┌──────────┐           │
      │  │  Skill   │  │  Self   │           │
      │  │  Shop    │  │ Learning│           │
      │  └──────────┘  └──────────┘           │
      └─────────────────────────────────────────┘
```

---

## File Tree

```
lazy-pie/
├── agents/
│   ├── __init__.py
│   ├── base.py                 # BaseAgent class
│   ├── ceo.py                 # CEO agent
│   ├── c_suite/
│   │   ├── cto.py
│   │   ├── cfo.py
│   │   └── cro.py
│   ├── engineering/
│   │   ├── director.py
│   │   ├── frontend/
│   │   │   ├── lead.py
│   │   │   ├── senior.py
│   │   │   ├── mid.py
│   │   │   └── junior.py
│   │   ├── backend/
│   │   ├── devops/
│   │   ├── qa/
│   │   ├── security/
│   │   └── mobile/
│   ├── sales/
│   ├── marketing/
│   ├── operations/
│   └── product/
├── departments/
│   ├── __init__.py
│   ├── engineering.py         # Department subgraph
│   ├── sales.py
│   ├── marketing.py
│   ├── operations.py
│   └── product.py
├── services/
│   ├── __init__.py
│   ├── obsidian_service.py      # Obsidian integration
│   ├── model_router.py       # Model selection
│   ├── skillshop.py         # Skill acquisition
│   ├── self_learning.py     # Learning system
│   └── communication.py     # Inter-agent messaging
├── db/
│   ├── __init__.py
│   ├── schema.py           # SQLAlchemy models
│   └── migrations/
├── tools/
│   ├── __init__.py
│   ├── upwork_scraper.py
│   ├── freelancer_scraper.py
│   └── proposal_generator.py
├── config/
│   ├── settings.py
│   └── agents.yaml         # Agent configurations
├── state/
│   ├── company_state.py   # Shared state schema
│   └── schemas.py
├── messages/
│   └── protocol.py       # AgentMessage schema
├── checkpoints/           # LangGraph checkpoint storage
├── tests/
│   ├── agents/
│   ├── services/
│   └── integration/
├── docs/                 # PRD, Issues, Specs
└── pyproject.toml
```

---

## Key Interfaces

### AgentMessage Schema
```python
class AgentMessage(TypedDict):
    sender: str          # agent_id (e.g., "engineering.frontend.lead")
    recipient: str      # agent_id or "broadcast"
    type: Literal["directive", "report", "request", "notification"]
    content: str      # Message text
    context: dict     # Additional context
    timestamp: float # Unix timestamp
    priority: Literal["low", "normal", "high", "urgent"]
```

### CompanyState Schema
```python
class CompanyState(TypedDict):
    # Board directives
    current_directives: list[Directive]
    directive_history: list[Directive]
    
    # Agent states
    agent_states: dict[str, AgentState]
    
    # Business
    pending_proposals: list[Proposal]
    active_projects: list[Project]
    
    # Department reporting
    department_reports: dict[str, DepartmentReport]
    
    # Learning
    feedback_logs: list[Feedback]
    performance_metrics: dict[str, float]
    
    # Communication
    message_queue: list[AgentMessage]
```

### BaseAgent Interface
```python
class BaseAgent:
    agent_id: str
    role: str
    department: str
    manager_id: str | None
    
    async def receive_directive(self, directive: Directive) -> None
    async def execute_task(self, task: Task) -> TaskResult
    async def report_status(self) -> StatusReport
    async def learn(self, feedback: Feedback) -> None
```

---

## Risk Register

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|-----------|--------|------------|
| 1 | Local models insufficient for complex reasoning | Medium | High | Cloud fallback for strategy tasks |
| 2 | Agent communication breakdown | Medium | High | Structured message protocol, logging |
| 3 | Obsidian concurrent write corruption | Low | Medium | Write queue + file locks |
| 4 | Upwork blocks automated access | High | High | Rate limiting, official APIs |
| 5 | Self-learning negative feedback loop | Medium | High | Constraint bounds, human oversight |

---

## Model Allocation

| Task Type | Primary Model | Fallback | Notes |
|----------|-------------|----------|-------|
| Strategy, PRD, complex reasoning | gemma4:e2b | cloud (GPT-4) | High context tasks |
| Code generation | qwen2.5-coder:7b | deepseek-coder:6.7b | Technical tasks |
| Quick tasks, summaries | phi4-mini:latest | smollm2:latest | Fast responses |
| Embeddings, semantic search | nomic-embed-text:latest | - | Local embeddings |
| Simple completions | smollm2:latest | phi4-mini | Light tasks |

---

## Operating Schedule

| Agent Type | Schedule | Trigger |
|-----------|----------|---------|
| Sales Discovery | 24/7 | Cron every 15 min |
| Proposal Writer | On discovery | Event-driven |
| Engineering | On task assignment | Event-driven |
| Board Notification | Immediate | Webhook |
| Self-Learning | Daily | Cron 2AM |
| Reporting | Daily | Cron 6AM |

---

## Communication Patterns

1. **CEO → C-Suite:** Supervisor pattern with conditional routing
2. **C-Suite → Directors:** Direct edges with report aggregation
3. **Director → Team:** Supervisor pattern within department
4. **Peer-to-peer within department:** Command-based handoffs for complex tasks
5. **Cross-department:** Via manager → message queue

---

## Execution Order

```
Phase 1 (Foundation):   #1, #2, #3, #4
Phase 2 (Core):         #5, #6
Phase 3 (Departments): #7, #8, #9
Phase 4 (Business):    #10, #11, #12
Phase 5 (Intelligence):#13, #14
Phase 6 (Integration):#15, #16, #17
Phase 7 (Polish):      #18, #19, #20
```

---

## Spec Approved

**Status:** Approved for execution
**Date:** 2026-04-24