from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Claude API (optional - uses local models when not set)
    anthropic_api_key: Optional[str] = None
    anthropic_model: Optional[str] = None

    # Redis
    redis_url: str = "redis://redis:6379/0"

    # Ollama
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_timeout: int = 180

    # Project Storage
    projects_dir: str = "/app/projects"

    # Celery
    celery_broker_url: str = "redis://redis:6379/0"
    celery_result_backend: str = "redis://redis:6379/1"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # RAM Watchdog
    ram_threshold_pause_gb: float = 17.0
    ram_threshold_resume_gb: float = 14.0

    # Obsidian (Persistent Memory)
    obsidian_vault_path: Optional[str] = None


settings = Settings()