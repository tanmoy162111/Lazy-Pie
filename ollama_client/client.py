import json
import logging
from typing import Optional, List, Dict, Any
import httpx

logger = logging.getLogger(__name__)

# Model routing - maps task types to installed Ollama models
MODEL_ROUTING = {
    "prd": "phi4-mini:latest",
    "code_write": "qwen2.5:3b",
    "code_review": "qwen2.5:3b",
    "qa": "phi4-mini:latest",
    "devops": "phi4-mini:latest",
    "marketing": "smollm2:latest",
    "reasoning": "phi4-mini:latest",
    "fallback": "qwen2.5:3b",
}

# Aliases for common variations
MODEL_ALIASES = {
    "qwen3:3b": "qwen2.5:3b",
    "gemma:2b": "gemma4:e2b",
    "gemma2b": "gemma4:e2b",
    "smollm3:3b": "smollm2:latest",
}


class OllamaClient:
    """Ollama client with model management and chat interface."""

    def __init__(self, base_url: str = "http://host.docker.internal:11434", timeout: int = 180):
        self.base_url = base_url
        self.timeout = timeout
        self._current_model: Optional[str] = None
        self._client = httpx.AsyncClient(timeout=timeout)

    def _resolve_model(self, model_key: str) -> str:
        """Resolve model key to actual model name with alias support."""
        model_name = MODEL_ROUTING.get(model_key, model_key)
        return MODEL_ALIASES.get(model_name, model_name)

    async def load_model(self, model_key: str) -> str:
        """Load a model into memory."""
        model_name = self._resolve_model(model_key)

        if self._current_model == model_name:
            logger.info(f"Model {model_name} already loaded")
            return model_name

        if self._current_model:
            await self.unload_model()

        try:
            response = await self._client.post(
                f"{self.base_url}/api/load",
                json={"model": model_name},
                timeout=30,
            )
            if response.status_code == 200:
                self._current_model = model_name
                logger.info(f"Loaded model: {model_name}")
                return model_name
            else:
                logger.error(f"Failed to load model: {response.status_code}")
                return model_name
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            return model_name

    async def unload_model(self):
        """Unload current model to free RAM."""
        if not self._current_model:
            return

        try:
            response = await self._client.post(
                f"{self.base_url}/api/unload",
                json={"model": self._current_model},
                timeout=30,
            )
            if response.status_code == 200:
                logger.info(f"Unloaded model: {self._current_model}")
                self._current_model = None
        except Exception as e:
            logger.error(f"Error unloading model: {e}")

    async def chat(
        self,
        model_key: str,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> str:
        """Send a chat request to Ollama."""
        model_name = self._resolve_model(model_key)

        if self._current_model != model_name:
            await self.load_model(model_key)

        payload = {
            "model": model_name,
            "messages": messages,
            "stream": False,
        }

        if system_prompt:
            payload["system"] = system_prompt

        try:
            response = await self._client.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                result = response.json()
                return result.get("message", {}).get("content", "")
            else:
                logger.error(f"Chat failed: {response.status_code}")
                return ""

        except Exception as e:
            logger.error(f"Chat error: {e}")
            return ""

    async def generate(
        self,
        model_key: str,
        prompt: str,
        system_prompt: Optional[str] = None,
    ) -> str:
        """Generate text using a model."""
        model_name = self._resolve_model(model_key)

        if self._current_model != model_name:
            await self.load_model(model_key)

        payload = {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
        }

        if system_prompt:
            payload["system"] = system_prompt

        try:
            response = await self._client.post(
                f"{self.base_url}/api/generate",
                json=payload,
                timeout=self.timeout,
            )

            if response.status_code == 200:
                result = response.json()
                return result.get("response", "")
            else:
                logger.error(f"Generate failed: {response.status_code}")
                return ""

        except Exception as e:
            logger.error(f"Generate error: {e}")
            return ""

    async def list_models(self) -> List[Dict[str, Any]]:
        """List available models."""
        try:
            response = await self._client.get(
                f"{self.base_url}/api/tags",
                timeout=30,
            )
            if response.status_code == 200:
                return response.json().get("models", [])
            return []
        except Exception as e:
            logger.error(f"List models error: {e}")
            return []

    async def get_current_model(self) -> Optional[str]:
        """Get currently loaded model."""
        return self._current_model

    async def close(self):
        """Close the client."""
        await self._client.aclose()


# Global instance
_ollama_client: Optional[OllamaClient] = None


def get_ollama_client() -> OllamaClient:
    """Get or create the global Ollama client."""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client