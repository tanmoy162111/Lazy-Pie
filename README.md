# Lazy Pie - AI Company Run by Agents

An AI-powered software company entirely managed by autonomous LangGraph agents. The system orchestrates 50+ agents in a hierarchical structure to discover business opportunities, generate proposals, and execute workflows with human-in-the-loop approvals.

## Architecture

### Agent Hierarchy

```
CEO (AI CEO)
├── CTO (Chief Technology Officer)
│   └── Engineering Department
│       ├── Directors → Managers → Engineers
│       └── Product Department
├── CFO (Chief Financial Officer)
│   └── Operations Department
└── CRO (Chief Revenue Officer)
    └── Sales & Marketing Departments
```

### Tech Stack

- **Orchestration**: LangGraph (state graphs, checkpoints, human-in-the-loop)
- **API Layer**: FastAPI with streaming support
- **LLM Backend**: Ollama (local), with optional OpenAI fallback
- **Database**: SQLite with SQLAlchemy ORM + Alembic migrations
- **Observability**: Structlog JSON logging, AgentEvent auditing
- **Task Queue**: Async task dispatch with heartbeat + reaper pattern

### Core Components

| Module | Description |
|--------|-------------|
| `agents/` | Hierarchical agent definitions (CEO, C-Suite, Departments) |
| `orchestrator/` | CompanyOrchestrator — workflow/task dispatch, reaper, approval watcher |
| `workflows/` | LangGraph pipelines (e.g., FreelanceOpportunityPipeline) |
| `services/` | Lead discovery, self-learning, notifications, Obsidian, model routing |
| `api/` | REST + SSE API (chat, agents, workflows, tasks, approvals, logs) |
| `db/` | SQLAlchemy models, migrations, session management |
| `messages/` | Inter-agent communication protocol |
| `tools/` | Upwork scraper, proposal generator |

## Features

- **Autonomous Business Operations**: Agents discover leads, score opportunities, draft proposals
- **Human-in-the-Loop**: Workflows pause for approval with configurable deadlines and auto-cancellation
- **Self-Learning**: Agents record feedback and performance metrics for continuous improvement
- **Lead Discovery**: Aggregates remote job feeds (RemoteOK, WeWorkRemotely, Himalayas, Remotive, WorkingNomads)
- **Streaming Chat**: SSE endpoint for real-time conversation with the CEO agent
- **Workflow Resumption**: Incomplete workflows + orphaned tasks automatically recovered on startup
- **Obsidian Integration**: Optional knowledge base sync
- **API Key Auth**: Optional bearer token authentication for API endpoints

## Installation

### Prerequisites

- Python ≥ 3.11
- [Ollama](https://ollama.com) running locally (default: `http://localhost:11434`)
- Git

### Setup

```bash
# Clone the repository
git clone <repo-url>
cd "Lazy pie"

# Install dependencies
pip install -e .

# (Optional) Install dev tools
pip install -e ".[dev]"
```

## Configuration

Copy the example environment file and configure:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# Required: Generate with `python -c "import secrets; print(secrets.token_hex(32))"`
# Leave empty to disable auth (dev mode)
API_SECRET_KEY=REPLACE_ME

# Ollama
OLLAMA_BASE_URL=http://localhost:11434

# Optional: Cloud model fallback
# OPENAI_API_KEY=sk-...

# Optional: Obsidian vault for knowledge base integration
OBSIDIAN_VAULT_PATH=

# Logging
LOG_LEVEL=INFO
```

### Ollama Models

The project uses two model roles (configured in `config/settings.py`):

- **Reasoning** (`model_reasoning`): Used by CEO for decision-making (default: `gemma4:e2b`)
- **Execution** (`model_execution`): Used by worker agents for task execution

Pull the default models:

```bash
ollama pull gemma4:e2b
```

## Running

### Start the API Server

```bash
python -m api.main
```

Or with uvicorn directly:

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Initialize the Agent Company (Non-Interactive)

```bash
python -m agents.main
```

### Database Migrations

```bash
alembic upgrade head
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/chat/ceo` | Streaming chat with CEO agent (SSE) |
| `GET` | `/agents` | List all agents |
| `POST` | `/directives` | Submit a new directive to the CEO |
| `GET` | `/workflows` | List workflow runs |
| `POST` | `/workflows` | Create a new workflow |
| `GET` | `/tasks` | List tasks |
| `POST` | `/approvals` | Approve or reject a pending workflow |
| `GET` | `/logs` | Query agent events and audit logs |

All endpoints (except `/health`) accept `X-API-Key` header when `API_SECRET_KEY` is configured.

### Chat with the CEO (Streaming)

```bash
curl -N -X POST http://localhost:8000/chat/ceo \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-key" \
  -d '{"message": "I want to expand into AI consulting", "thread_id": "thread-1"}'
```

## Workflow: Freelance Opportunity Pipeline

The flagship workflow automates the business development lifecycle:

```
1. discover_projects  →  scrape remote job feeds
2. score_fit         →  analyst agent scores opportunities
3. draft_proposal    →  proposal writer generates draft
4. await_approval    →  pause for human approval (24h deadline)
5. export_proposal   →  export approved proposal to markdown
```

Workflows can be triggered via the API or programmatically:

```python
from orchestrator.company_orchestrator import CompanyOrchestrator
from workflows.freelance_opportunity_pipeline import FreelanceOpportunityPipeline

# After bootstrap
pipeline = FreelanceOpportunityPipeline(orchestrator)
wf = await pipeline.run("Find Python freelancing opportunities")
```

## Testing

```bash
# Run all tests
pytest

# Run specific test
pytest tests/test_agents.py -v

# With async support
pytest tests/ -v
```

## Project Structure

```
lazy-pie/
├── agents/              # Agent definitions (CEO, C-Suite, Departments)
│   ├── base.py          # BaseAgent, HierarchicalAgent
│   ├── ceo.py           # CEO agent with LangGraph conversation graph
│   ├── c_suite/         # CTO, CFO, CRO
│   ├── engineering/     # Engineering team
│   ├── sales/           # Sales team
│   └── operations/      # Operations + Product teams
├── api/                 # FastAPI application
│   ├── main.py          # App factory, lifespan, middleware
│   └── routers/         # Endpoint routers (chat, agents, workflows, etc.)
├── orchestrator/        # CompanyOrchestrator
│   └── company_orchestrator.py  # Task dispatch, reaper, approval watcher
├── workflows/           # LangGraph workflow pipelines
│   └── freelance_opportunity_pipeline.py
├── services/            # Shared services
│   ├── lead_discovery.py    # RSS/JSON feed scrapers
│   ├── self_learning.py     # Feedback + performance tracking
│   ├── model_router.py      # Ollama/OpenAI model selection
│   ├── notification_service.py
│   ├── obsidian_service.py   # Obsidian vault sync
│   └── skillshop.py         # Agent skill management
├── db/                  # Database layer
│   ├── schema.py        # SQLAlchemy models + session factory
│   └── init.py          # DB initialization
├── alembic/             # Database migrations
├── tools/               # External tool integrations
│   ├── upwork_scraper.py
│   └── proposal_generator.py
├── messages/            # Inter-agent message protocol
├── config/              # Settings (pydantic-settings)
├── tests/               # Test suite
├── pyproject.toml       # Project metadata + dependencies
├── alembic.ini          # Alembic configuration
└── .env.example         # Environment variable template
```

## Development

### Code Quality

```bash
# Lint
ruff check .

# Format
ruff format .

# Type check
mypy .
```

### Adding a New Agent

1. Create a new module in the appropriate department folder under `agents/`
2. Subclass `BaseAgent` or `HierarchicalAgent` from `agents/base.py`
3. Register the agent in the relevant `create_*_team()` function in `agents/`
4. Add corresponding tests in `tests/`

### Adding a New Workflow

1. Create a new file in `workflows/` defining steps and the pipeline class
2. Use `CompanyOrchestrator.create_workflow()` to initialize
3. Add tasks via `TaskRun` records with idempotency keys
4. Use `AWAITING_APPROVAL` state for human-in-the-loop gates

## License

MIT
