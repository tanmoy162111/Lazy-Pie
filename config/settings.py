from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    ollama_base_url: str = "http://localhost:11434"
    openai_api_key: str | None = None
    obsidian_vault_path: str | None = None

    log_level: str = "INFO"

    # Issue #1
    ollama_timeout: float = 90.0
    ollama_max_retries: int = 3

    default_models: dict = {
        "reasoning": "gemma4:e2b",
        "code": "qwen2.5-coder:7b",
        "quick": "phi4-mini:latest",
        "embedding": "nomic-embed-text:latest",
        "simple": "smollm2:latest",
    }

    # Issue #2
    api_secret_key: str = ""
    cors_origins: list[str] = ["http://localhost:5173"]

    @field_validator("api_secret_key")
    @classmethod
    def key_must_be_32_chars(cls, v: str) -> str:
        if v and len(v) < 32:
            raise ValueError("API_SECRET_KEY must be at least 32 characters")
        return v

    # Issue #6
    scraper_platforms: list[str] = [
        "remoteok", "weworkremotely", "remotive",
        "himalayas", "jobicy", "workingnomads",
    ]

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

    def get_obsidian_path(self) -> Path | None:
        if self.obsidian_vault_path:
            return Path(self.obsidian_vault_path)
        return None


settings = Settings()
