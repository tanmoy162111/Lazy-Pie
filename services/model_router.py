from enum import Enum
from typing import Optional, Literal
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


class TaskType(str, Enum):
    REASONING = "reasoning"
    CODE = "code"
    QUICK = "quick"
    EMBEDDING = "embedding"
    SIMPLE = "simple"
    CHAT = "chat"


class ModelInfo(BaseModel):
    name: str
    provider: Literal["ollama", "openai"] = "ollama"
    context_window: int = 4096
    supports_streaming: bool = True


class ModelRouter:
    DEFAULT_MODELS = {
        TaskType.REASONING: ModelInfo(name="gemma4:e2b", context_window=8192),
        TaskType.CODE: ModelInfo(name="qwen2.5-coder:7b", context_window=4096),
        TaskType.QUICK: ModelInfo(name="phi4-mini:latest", context_window=2048),
        TaskType.SIMPLE: ModelInfo(name="smollm2:latest", context_window=2048),
        TaskType.EMBEDDING: ModelInfo(name="nomic-embed-text:latest", context_window=2048),
        TaskType.CHAT: ModelInfo(name="gemma4:e2b", context_window=8192),
    }
    
    CLOUD_FALLBACK = {
        TaskType.REASONING: ModelInfo(name="gpt-4", provider="openai", context_window=128000),
        TaskType.CODE: ModelInfo(name="gpt-4", provider="openai", context_window=128000),
        TaskType.CHAT: ModelInfo(name="gpt-4", provider="openai", context_window=128000),
    }
    
    def __init__(
        self,
        base_url: str = "http://localhost:11434",
        default_models: Optional[dict[TaskType, ModelInfo]] = None,
        cloud_fallback: Optional[dict[TaskType, ModelInfo]] = None,
        enable_cloud_fallback: bool = True
    ):
        self.base_url = base_url
        self.models = default_models or self.DEFAULT_MODELS
        self.cloud_fallback = cloud_fallback or self.CLOUD_FALLBACK
        self.enable_cloud_fallback = enable_cloud_fallback
        self._cache: dict[str, any] = {}
    
    def classify_task(self, task: str) -> TaskType:
        task_lower = task.lower()
        
        if any(keyword in task_lower for keyword in [
            "implement", "build", "create", "write code", "function",
            "class", "api", "endpoint", "database", "query"
        ]):
            return TaskType.CODE
        
        if any(keyword in task_lower for keyword in [
            "analyze", "strategy", "plan", "evaluate", "compare",
            "decide", "recommend", "research", "understand"
        ]):
            return TaskType.REASONING
        
        if any(keyword in task_lower for keyword in [
            "embed", "search", "similarity", "vector", "semantic"
        ]):
            return TaskType.EMBEDDING
        
        if any(keyword in task_lower for keyword in [
            "quick", "simple", "short", "summarize", "translate"
        ]):
            return TaskType.QUICK
        
        if any(keyword in task_lower for keyword in [
            "chat", "conversation", "talk", "respond"
        ]):
            return TaskType.CHAT
        
        return TaskType.SIMPLE
    
    def get_model(self, task: str, prefer_cloud: bool = False) -> ModelInfo:
        task_type = self.classify_task(task)
        
        if prefer_cloud and self.enable_cloud_fallback and task_type in self.cloud_fallback:
            logger.info(f"Using cloud fallback for {task_type}")
            return self.cloud_fallback[task_type]
        
        return self.models.get(task_type, self.models[TaskType.SIMPLE])
    
    def select_model(
        self,
        task: str,
        context_length: Optional[int] = None,
        use_cloud_fallback: bool = False
    ) -> ModelInfo:
        model = self.get_model(task, prefer_cloud=use_cloud_fallback)
        
        if context_length and model.context_window < context_length:
            if self.enable_cloud_fallback and model.provider == "ollama":
                logger.warning(
                    f"Context length {context_length} exceeds {model.name} limit, "
                    f"checking cloud fallback"
                )
                if self.classify_task(task) in self.cloud_fallback:
                    return self.cloud_fallback[self.classify_task(task)]
        
        return model
    
    async def list_available_models(self) -> list[str]:
        try:
            import httpx
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/api/tags")
                if response.status_code == 200:
                    data = response.json()
                    return [m["name"] for m in data.get("models", [])]
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
        
        return list(self.models.values())


class SimpleModelRouter:
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
    
    def select(self, task: str) -> str:
        router = ModelRouter(base_url=self.base_url)
        return router.select_model(task).name


def get_default_router() -> ModelRouter:
    return ModelRouter()


if __name__ == "__main__":
    import sys
    
    router = ModelRouter()
    
    test_tasks = [
        "Build a REST API endpoint",
        "Analyze the company strategy",
        "Summarize this text",
        "Search for similar projects",
        "Quick response to user"
    ]
    
    for task in test_tasks:
        model = router.select_model(task)
        print(f"Task: {task}")
        print(f"  -> Model: {model.name} ({model.provider})")
        print(f"  -> Task type: {router.classify_task(task)}")
        print()