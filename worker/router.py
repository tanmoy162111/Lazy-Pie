"""
Task routing for the worker.
Routes tasks to the correct model based on task_type.
"""

# Deterministic routing table - no LLM inference needed
# kimi-k2.6:cloud is available in Ollama - routes to local 64GB+ machine for agentic tasks
ROUTING_TABLE = {
    "prd": "phi4-mini",
    "code_write": "qwen3:3b",
    "code_review": "gemma2b",
    "qa": "phi4-mini",
    "devops": "phi4-mini",
    "marketing": "smollm3:3b",
    "reasoning": "phi4-mini",  # Local only - no Claude API
    "agent": "kimi-k2.6:cloud",  # Agentic/long-horizon tasks
    "fallback": "smollm3:3b",
}

# Model key to display name
MODEL_NAMES = {
    "phi4-mini": "Phi-4 Mini",
    "qwen3:3b": "Qwen 3B",
    "gemma2b": "Gemma 2B",
    "smollm3:3b": "SmolLM3",
    "kimi-k2.6:cloud": "Kimi K2.6",
}


def get_model_for_task(task_type: str) -> str:
    """Get model key for a task type."""
    return ROUTING_TABLE.get(task_type, ROUTING_TABLE["fallback"])


def get_model_name(model_key: str) -> str:
    """Get display name for a model."""
    return MODEL_NAMES.get(model_key, model_key)


def get_queue_for_task(task_type: str) -> str:
    """Get Celery queue for task type.
    
    Tasks are batched by model to minimize cold swaps.
    """
    model = get_model_for_task(task_type)
    return f"queue_{model.replace(':', '_')}"
