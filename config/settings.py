from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")
    
    ollama_base_url: str = "http://localhost:11434"
    openai_api_key: Optional[str] = None
    obsidian_vault_path: Optional[str] = None
    
    log_level: str = "INFO"
    
    default_models: dict = {
        "reasoning": "gemma4:e2b",
        "code": "qwen2.5-coder:7b",
        "quick": "phi4-mini:latest",
        "embedding": "nomic-embed-text:latest",
        "simple": "smollm2:latest",
    }
    
    @property
    def model_reasoning(self) -> str:
        return self.default_models.get("reasoning", "gemma4:e2b")

    @property
    def model_code(self) -> str:
        return self.default_models.get("code", "qwen2.5-coder:7b")

    @property
    def model_quick(self) -> str:
        return self.default_models.get("quick", "phi4-mini:latest")

    @property
    def model_simple(self) -> str:
        return self.default_models.get("simple", "smollm2:latest")

    def get_obsidian_path(self) -> Optional[Path]:
        if self.obsidian_vault_path:
            return Path(self.obsidian_vault_path)
        return None


settings = Settings()