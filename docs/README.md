# Lazy Pie - AI Company Run by Agents

## Quick Start

```bash
# Install dependencies
pip install -e .

# Set up environment
copy .env.example .env
# Edit .env with your settings

# Run the company
python -m agents.main
```

## Structure

```
lazy-pie/
├── agents/          # 50 AI agents
│   ├── base.py     # BaseAgent class
│   ├── ceo.py      # CEO agent
│   ├── c_suite/    # CTO, CFO, CRO
│   ├── engineering/
│   ├── sales/
│   ├── marketing/
│   ├── operations/
│   └── product/
├── services/        # Core services
│   ├── obsidian_service.py
│   ├── model_router.py
│   ├── skillshop.py
│   ├── self_learning.py
│   └── notification_service.py
├── tools/           # Business tools
│   ├── upwork_scraper.py
│   └── proposal_generator.py
├── db/             # Database
├── messages/        # Communication protocol
└── tests/          # Test suite
```

## Running Agents

```python
import asyncio
from agents.ceo import create_ceo_agent
from agents.c_suite import create_all_c_suite
from agents.engineering import create_engineering_team

async def main():
    ceo = await create_ceo_agent()
    c_suite = await create_all_c_suite()
    engineering = await create_engineering_team()
    
    print(f"Company running with {1 + 3 + len(engineering)} agents")

asyncio.run(main())
```

## Key Services

### Model Router
Routes tasks to appropriate models:
- `gemma4:e2b` - Reasoning, strategy
- `qwen2.5-coder:7b` - Code generation
- `phi4-mini:latest` - Quick tasks
- `nomic-embed-text:latest` - Embeddings

### Obsidian Integration
All agents can read/write to Obsidian vault for persistent memory.

### Skillshop
Agents can request and install new skills through hierarchy approval.

### Self-Learning
Agents track performance and improve through feedback.

## Board Communication

The Board (you) communicates with the CEO:
1. Share vision/directives
2. CEO distributes to C-suite
3. C-suite manages departments
4. Board receives notifications for approvals

## Environment Variables

```env
OLLAMA_BASE_URL=http://localhost:11434
OPENAI_API_KEY=sk-...  # Optional
OBSIDIAN_VAULT_PATH=/path/to/vault
LOG_LEVEL=INFO
```

## Testing

```bash
pytest tests/ -v
```