# Features Research: Solo AI Software Company

## Table Stakes (system is unusable without these)

| Feature | Why mandatory |
|---|---|
| Deterministic task routing (not LLM-inferred) | Non-deterministic routing causes silent misdirection; tasks routed to wrong model produce wrong output |
| Structured output validation (Pydantic) on every LLM response | LLMs return malformed JSON silently; without validation the pipeline continues with corrupt data |
| Retry logic with backoff on all LLM calls | Local models time out; cloud APIs throttle; without retry the pipeline halts on transient failures |
| Persistent task state (tasks.json) | If Celery worker crashes, pipeline state is lost; persistence enables recovery without re-running everything |
| RAM watchdog with auto-pause/resume | Without this, the system OOMs silently and all Docker containers die |
| Human checkpoint blocking (not advisory) | The pipeline must actually stop at checkpoints — advisory-only checkpoints are ignored under automation |
| Idempotent task design | Re-running a failed task must produce the same result; without idempotency, retries create duplicate commits or duplicate invoices |
| Model fallback (smollm3 as universal fallback) | If qwen3 or phi4-mini fail to load, the pipeline must degrade gracefully rather than halt |

## Differentiators (quality advantage)

| Feature | Value |
|---|---|
| Task batching by model_key | Groups all qwen3 tasks together, then phi4mini, then smollm3 — minimises Ollama cold-swap latency by 60-80% |
| Claude tool_choice: any enforcement | Guarantees Claude never routes via prose; makes agent handoffs deterministic and testable |
| Per-project cost tracking | Owner can see exactly how much each project costs in Claude API tokens |
| Ambiguous task routing with owner confirmation | Instead of silently misdirecting, surfaces routing uncertainty to the owner |
| Pipeline progress in portal (real-time via polling) | Owner can watch the pipeline advance without checking logs |

## Agent Communication Patterns

**Best pattern for this system: Shared State + Task Queue**

```
Claude (CEO) → writes task to Celery queue
Celery worker → reads task, calls Ollama, writes result to tasks.json
Next task → reads previous result from tasks.json as input
```

- Each agent reads its input from `tasks.json` (previous agent's output)
- Each agent writes its output to `tasks.json` (next agent's input)
- Claude reads `tasks.json` at each checkpoint to summarise progress

**Anti-pattern to avoid:** Direct agent-to-agent calls (A calls B calls C)
- Creates synchronous chains that block the queue
- One failure cascades to all downstream agents
- Cannot retry individual steps independently

## Failure Recovery Patterns

| Pattern | Implementation |
|---|---|
| Retry with exponential backoff | Celery `max_retries=3`, `default_retry_delay=5`, `countdown=5**retry_count` |
| Checkpoint-as-failure-surface | Failed tasks create a `failed` approval item in `/approvals` — owner sees it and can retry or abort |
| Code fix loop | If QA fails, re-enqueue `code_write` + `code_review` with the test failure as additional context (max 3 rounds) |
| Graceful model fallback | `get_model_with_fallback(model_key)` tries primary, falls back to smollm3 on pull/load failure |
| Pipeline state recovery | `tasks.json` is the source of truth; restarting the worker re-queues all `in_progress` tasks |

## Anti-Features (explicitly avoid building)

| Anti-feature | Why to avoid |
|---|---|
| Real-time WebSocket agent communication | Polling every 10s is sufficient for a single-user system; WebSockets add connection management complexity |
| Agent memory / conversation history across projects | Each project is isolated; shared memory across projects creates context pollution |
| Auto-deploy without checkpoint | Deployment without human approval is dangerous for a production system |
| Parallel code generation for the same feature | Two agents writing the same file creates merge conflicts; sequential is correct here |
| LLM-based routing fallback | If the routing table fails, fail loudly with ValueError — never silently fall through to an LLM guess |
| Dashboard analytics / metrics beyond cost tracking | Premature optimisation; add after the pipeline works reliably |
| Plugin system / extensible agent registry | Adds abstraction complexity; hardcode the 3 model slots until the need for extensibility is proven |

## Feature Dependencies

```
RAM watchdog → must exist before any Ollama inference
Routing table → must exist before task queue
Task queue → must exist before any department agent
Project state persistence → must exist before pipeline orchestration
Checkpoint system → must exist before pipeline orchestration
Department agents (3) → must all exist before end-to-end pipeline
End-to-end pipeline → must work before portal is meaningful
PDF invoice → depends on Biz/Finance agent + project state
Portal → depends on checkpoint system + project state
```
