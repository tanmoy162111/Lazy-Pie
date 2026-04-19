# Architecture Research: Solo AI Software Company

## Component Map

```
┌─────────────────────────────────────────────────────────┐
│  Owner (browser / terminal)                             │
└──────────────┬──────────────────────────────────────────┘
               │ POST /chat  │  GET /approvals
               ▼
┌─────────────────────────────────────────────────────────┐
│  nginx (port 80)                                        │
│  /api/* → orchestrator:8000                             │
│  /*     → portal:3000                                   │
└──────┬──────────────────────────────────────────────────┘
       │
       ├──────────────────────────────────┐
       ▼                                  ▼
┌──────────────────┐            ┌────────────────────┐
│  FastAPI          │            │  Next.js Portal    │
│  orchestrator     │◄──polling──│  (port 3000)       │
│  (port 8000)      │            └────────────────────┘
│                   │
│  /chat            │──► Claude API (Sonnet 4.6)
│  /approvals       │      tool_choice: any
│  /health          │      → route_task tool calls
│  /tasks           │
└──────┬────────────┘
       │ enqueue tasks
       ▼
┌──────────────────┐
│  Redis           │◄──► Celery Workers (x2)
│  (port 6379)     │           │
│  broker +        │           │ infer()
│  result backend  │           ▼
└──────────────────┘  ┌────────────────────┐
                       │  Ollama            │
                       │  (host:11434)      │
                       │                   │
                       │  qwen3:3b          │
                       │  phi4-mini         │
                       │  smollm3:3b        │
                       └────────────────────┘
       │
       ▼
┌──────────────────────────────────────────┐
│  projects/{slug}/                        │
│  ├── brief.json                          │
│  ├── PRD.md                              │
│  ├── tasks.json                          │
│  ├── logs/                               │
│  └── invoices/                           │
└──────────────────────────────────────────┘
```

## Data Flow Through the Pipeline

```
1. Owner sends brief via POST /chat
   └─► Claude extracts intent → calls route_task tool
       └─► task enqueued: {type: "prd", model_key: "phi4mini", payload: brief}

2. Celery worker picks up prd task
   └─► swap_model("phi4-mini") if not loaded
   └─► ollama.chat(phi4-mini, product_prd.txt system prompt, brief)
   └─► output → projects/{slug}/PRD.md
   └─► task status → "complete" in tasks.json

3. Claude sees PRD complete → creates CHECKPOINT 1 approval
   └─► pipeline blocks → GET /approvals shows pending item
   └─► owner approves via POST /approvals/respond

4. Claude breaks PRD into code tasks → enqueues batch
   └─► [code_write, code_write, code_write] (all model_key: qwen3)
   └─► [code_review, code_review, code_review] (all model_key: qwen3)
   (batched — qwen3 loaded once for all 6 tasks)

5. Celery processes qwen3 batch
   └─► swap_model("qwen3:3b") once
   └─► write code → commit via gitpython
   └─► review code → return {approved: bool, issues: [...]}
   └─► if not approved → re-enqueue code_write (max 3x)

6. Claude sees code approved → enqueues qa + devops
   └─► [qa, devops] (model_key: phi4mini)
   └─► swap_model("phi4-mini")
   └─► qa: generate tests → run pytest → write results
   └─► devops: generate Dockerfile + ci.yml

7. Claude sees tests pass → creates CHECKPOINT 2 approval
   └─► owner approves deploy
   └─► GitHub Actions triggered

8. Claude enqueues invoice task
   └─► [invoice] (model_key: smollm3)
   └─► swap_model("smollm3:3b")
   └─► generate invoice data → render PDF → save

9. CHECKPOINT 3: owner approves invoice
   └─► pipeline complete
```

## State Persistence Recommendation

**Use filesystem JSON** (not SQLite, not Redis persistence):

- `projects/{slug}/brief.json` — immutable after checkpoint 1
- `projects/{slug}/tasks.json` — append-only, status updates in-place
- `projects/{slug}/logs/` — one file per event type
- `projects/{slug}/invoices/` — PDF files

**Why not SQLite:** Single user, no concurrent writes, no query complexity — filesystem JSON is simpler and directly readable/debuggable.

**Why not Redis persistence:** Redis is for the task queue, not project state. Mixing concerns creates confusion during recovery.

## Agent Department Structure

Each department = one Python file + one system prompt text file:

```
orchestrator/departments/
├── engineering.py     ← write_code(), review_code()   [qwen3]
├── product.py         ← write_prd()                   [phi4mini]
├── qa.py              ← generate_tests(), run_tests()  [phi4mini]
├── devops.py          ← generate_dockerfile(), gen_ci() [phi4mini]
├── biz_dev.py         ← write_proposal()               [smollm3]
├── finance.py         ← generate_invoice_data()        [smollm3]
└── client_ops.py      ← draft_status_update()          [smollm3]

agents/prompts/
├── product_prd.txt
├── qa_testgen.txt
├── devops_dockerfile.txt
├── biz_proposal.txt
└── finance_invoice.txt
```

Each department function: `infer(model_key, system_prompt, user_input) → str`

## Recommended Build Order

```
Phase 1: Config + FastAPI skeleton + /health
  (nothing depends on nothing — pure foundation)

Phase 2: Celery + Redis + Ollama client + Router
  (these are independent and can be developed in parallel)

Phase 3: Department agents (3 Python files)
  (all depend on Phase 2; can be developed in parallel)

Phase 4: Approval system + Project state
  (prerequisite for pipeline orchestration)

Phase 5: End-to-end pipeline
  (depends on everything in Phase 3 and 4)

Phase 6: Docker Compose + GitHub Actions
  (can be developed in parallel with Phase 3-5)

Phase 7: PDF invoice + Next.js portal
  (portal depends on approval system; invoice depends on finance agent)

Phase 8: P2 features
  (brief form, cost tracking, ambiguous routing)
```

## Portal ↔ Backend Communication

**Recommended: Server-Side Rendering + polling (not WebSockets)**

- `getServerSideProps` in Next.js fetches from FastAPI on each page load
- Client-side `setInterval(fetch, 10000)` for live updates on project detail page
- Approval actions: Next.js API route (`pages/api/approvals/respond.ts`) proxies to FastAPI

**Why not WebSockets:** Single user, 10s polling is responsive enough, no persistent connection management needed.

**Why not SSE:** SSE is one-directional; polling handles both read (status) and write (approvals) symmetrically.

## Suggested Monorepo Layout

```
solo-company/
├── orchestrator/          # FastAPI app + Celery + agents
│   ├── main.py
│   ├── router.py
│   ├── pipeline.py        # end-to-end orchestration
│   ├── project_store.py   # filesystem state management
│   ├── claude_client.py
│   ├── ollama_client.py
│   ├── task_queue.py
│   ├── approval.py
│   ├── ram_monitor.py
│   └── departments/
├── agents/
│   ├── prompts/           # .txt system prompts
│   └── codex/task_templates/
├── config/
│   ├── settings.py
│   └── rate_card.json
├── projects/              # runtime project data
├── client-portal/         # Next.js app
├── infra/                 # Docker + nginx
├── .github/workflows/
├── .planning/             # GSD planning artifacts
├── docs/                  # PRD, issues
├── .env.example
└── requirements.txt
```
