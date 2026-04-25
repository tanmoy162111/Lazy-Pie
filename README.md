# Lazy Pie - AI Company Run by Agents

An AI-powered software company managed by 50 LangGraph agents.

## Setup

1. Install dependencies:
   ```bash
   pip install -e .
   ```

2. Copy `.env.example` to `.env` and configure:
   - `OLLAMA_BASE_URL`: URL for local Ollama instance
   - `OBSIDIAN_VAULT_PATH`: Path to Obsidian vault
   - Optional: `OPENAI_API_KEY` for cloud fallback

3. Initialize database:
   ```bash
   python -m db.init
   ```

## Architecture

The company consists of:
- 50 LangGraph agents in hierarchical structure
- CEO → CTO/CFO/CRO → Directors → Managers → ICs
- Departments: Engineering, Sales, Marketing, Operations, Product
- Shared services: Obsidian, Model Router, Skillshop, Self-Learning

## Running

```bash
python -m agents.main
```