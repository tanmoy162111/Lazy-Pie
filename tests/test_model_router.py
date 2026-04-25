import pytest
from services.model_router import ModelRouter, SimpleModelRouter, TaskType


class TestModelRouter:
    def test_classify_code_task(self):
        router = ModelRouter()
        
        assert router.classify_task("Build a REST API") == TaskType.CODE
        assert router.classify_task("Write function to process data") == TaskType.CODE
        assert router.classify_task("Create database schema") == TaskType.CODE
    
    def test_classify_reasoning_task(self):
        router = ModelRouter()
        
        assert router.classify_task("Analyze the company strategy") == TaskType.REASONING
        assert router.classify_task("Evaluate different approaches") == TaskType.REASONING
        assert router.classify_task("Research market trends") == TaskType.REASONING
    
    def test_classify_quick_task(self):
        router = ModelRouter()
        
        assert router.classify_task("Summarize this text") == TaskType.QUICK
        assert router.classify_task("Quick translation") == TaskType.QUICK
    
    def test_classify_embedding_task(self):
        router = ModelRouter()
        
        assert router.classify_task("Search for similar projects") == TaskType.EMBEDDING
        assert router.classify_task("Find semantic matches") == TaskType.EMBEDDING
    
    def test_classify_chat_task(self):
        router = ModelRouter()
        
        assert router.classify_task("Chat with user") == TaskType.CHAT
        assert router.classify_task("Conversation response") == TaskType.CHAT
    
    def test_get_model_code(self):
        router = ModelRouter()
        
        model = router.get_model("Build a REST API")
        assert model.name == "qwen2.5-coder:7b"
    
    def test_get_model_reasoning(self):
        router = ModelRouter()
        
        model = router.get_model("Analyze the company strategy")
        assert model.name == "gemma4:e2b"
    
    def test_get_model_quick(self):
        router = ModelRouter()
        
        model = router.get_model("Summarize this text")
        assert model.name == "phi4-mini:latest"
    
    def test_cloud_fallback(self):
        router = ModelRouter(enable_cloud_fallback=True)
        
        model = router.get_model("Analyze strategy", prefer_cloud=True)
        assert model.provider == "openai"
    
    def test_default_models_exist(self):
        router = ModelRouter()
        
        assert TaskType.CODE in router.models
        assert TaskType.REASONING in router.models
        assert TaskType.QUICK in router.models
        assert TaskType.SIMPLE in router.models
        assert TaskType.EMBEDDING in router.models
    
    def test_select_model_with_context(self):
        router = ModelRouter()
        
        model = router.select_model("Analyze strategy", context_length=10000)
        assert model is not None


class TestSimpleModelRouter:
    def test_select_returns_model_name(self):
        router = SimpleModelRouter()
        
        model_name = router.select("Build API")
        assert isinstance(model_name, str)
        assert model_name in [
            "gemma4:e2b",
            "qwen2.5-coder:7b",
            "phi4-mini:latest",
            "smollm2:latest",
            "gpt-4"
        ]