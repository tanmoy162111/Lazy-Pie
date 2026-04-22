# Solo AI Company v2.0 — Quick Start Guide

**Control your entire software company from opencode.**

---

## Prerequisites (Free Docker)

1. **Docker Desktop Free** - 2GB limit
2. **Ollama** (runs on host, NOT in Docker)
3. **Redis** (via Docker or host)

**Architecture Change for Free Docker:**
```
┌─────────────────┐
│   OLLAMA        │  ← Runs on Windows host
│   (outside)    │
└────────┬────────┘
         │ connects via host.docker.internal
         ▼
┌─────────────────────────────────────┐
│        DOCKER CONTAINER              │
│  ┌──────────┐  ┌───────────┐       │
│  │FastAPI  │  │  Celery   │       │  ← 2GB total limit
│  │(2GB)    │  │ (1GB)    │       │
│  └──────────┘  └───────────┘       │
│        + Redis (512MB)             │
└─────────────────────────────────────┘
```

---

## Setup

### 1. Ollama (on Windows host - NOT Docker)

```powershell
# Make sure Ollama is running on Windows (not in Docker)
ollama pull phi4-mini
ollama pull qwen3:3b
ollama pull gemma:2b
ollama pull smollm3:3b
```

### 2. Start Docker Stack

```bash
cd C:/Projects/Lazy pie
docker compose up -d
```

Services:
| Service | URL | Purpose |
|--------|-----|---------|
| Orchestrator | http://localhost:8000 | API + chat |
| Portal | http://localhost:3000 | Project UI |
| Redis | localhost:6379 | Task queue |

### 2. Test Health

```bash
curl http://localhost:8000/health
```

Expected:
```json
{
  "status": "ok",
  "ram_gb": 2.5,
  "active_model": null,
  "queue_depth": 0
}
```

---

## opencode Commands

### Create a New Project

```
You: I want to build an e-commerce API for my store

System: I'll create a new project. To get started:
1. What does the API need to do? (products, orders, etc.)
2. Any specific features?
3. What's the target timeline?
```

### Check Project Status

```
You: What's the status of my project?

System: Active projects:
- ecommerce-api: building (60% complete)
  - PRD: ✅ done
  - Code: 🟡 in progress
  - Tests: ⬜ pending
```

### Approve a Checkpoint

```
You: Approve the brief for ecommerce-api

System: Brief checkpoint APPROVED.
Pipeline continues...
```

### Find Jobs (BizDev)

```
You: Find me jobs for AI agents on Upwork

System: Found 12 jobs.
Qualifying leads...
Top 3:
1. [Job] - $500 - AI chatbot - FIT: 4/5
2. [Job] - $800 - RAG system - FIT: 5/5
3. [Job] - $300 - Automation - FIT: 3/5

You: Generate proposal for job #2
System: Here's the proposal. Approve to submit?
```

---

## API Endpoints

### Projects
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /projects | Create project |
| GET | /projects | List projects |
| GET | /projects/{slug} | Project detail |
| GET | /checkpoints | Pending approvals |
| POST | /checkpoints/{slug}/{cp} | Approve/reject |

### BizDev
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /bizdev/search | Scrape jobs |
| GET | /bizdev/leads | View leads |
| POST | /bizdev/proposal | Generate proposal |
| GET | /bizdev/proposals | List proposals |

### System
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /health | System status |
| POST | /chat | Chat with opencode |

---

## Model Routing

| Task | Model | When |
|------|-------|------|
| Code Write | qwen3:3b | Primary code generation |
| Code Review | gemma:2b | Bug detection, quality |
| PRD | phi4-mini | Requirements |
| QA Tests | phi4-mini | Test generation |
| DevOps | phi4-mini | Dockerfile, CI |
| Marketing | smollm3:3b | Proposals, content |
| Reasoning | claude | Complex decisions |

---

## Checkpoints (3 Approval Gates)

1. **Brief** — Confirm the project scope
2. **Deploy** — Approve before production
3. **Marketing** — Approve before client delivery

---

## Configuration (.env)

```env
# Required
ANTHROPIC_API_KEY=sk-ant-...

# Optional - Obsidian for memory
OBSIDIAN_VAULT_PATH=C:/Users/You/Documents/AI-Company-Vault

# Deployment (for GitHub Actions)
DEPLOY_SSH_HOST=your-server-ip
DEPLOY_SSH_USER=root
```

---

## Troubleshooting

### RAM High?
- Watchdog pauses at 17GB, resumes at 14GB
- Check: `GET /health`

### Jobs Not Scraping?
- Upwork: May need API access
- LinkedIn: Requires authentication

### Model Not Loading?
- Run: `ollama list` to check available

---

## Architecture Overview

```
opencode
    │
    ▼
FastAPI Orchestrator (:8000)
    │
    ├── Projects API
    ├── Checkpoints
    ├── BizDev
    └── Chat
    │
    ▼ (async)
Celery Worker + Redis
    │
    ▼
Ollama Models → Code → Deploy
```

---

## Support

- **Health check:** `GET /health`
- **Queue status:** `GET /tasks`
- **Logs:** Check Docker container logs

---

**Ready?** Tell opencode what to build! 🚀