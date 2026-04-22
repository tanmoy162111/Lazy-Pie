from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Redis
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    # Ollama (connects to host's Ollama - runs outside Docker)
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_timeout: int = 180

    # Project Storage
    projects_dir: str = "/app/projects"

    # Claude API
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-sonnet-4-20250514"

    # RAM thresholds (adjusted for Free Docker)
    ram_threshold_pause_gb: float = 4.0
    ram_threshold_resume_gb: float = 2.5


settings = Settings()