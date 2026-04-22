import psutil
import os
from typing import Optional

from .config import settings
from .models import HealthResponse


class HealthService:
    def __init__(self):
        self._active_model: Optional[str] = None

    @property
    def active_model(self) -> Optional[str]:
        return self._active_model

    @active_model.setter
    def active_model(self, value: Optional[str]):
        self._active_model = value

    def get_ram_usage_gb(self) -> float:
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 ** 3)

    def get_system_ram_gb(self) -> float:
        return psutil.virtual_memory().total / (1024 ** 3)

    def get_queue_depth(self) -> int:
        try:
            from celery import Celery
            app = Celery()
            app.config_from_object({"broker_url": settings.celery_broker_url})
            inspector = app.control.inspect()
            stats = inspector.stats()
            if stats:
                return sum(s.get("pool", {}).get("max", 0) for s in stats.values())
            return 0
        except Exception:
            return 0

    def get_health(self, checkpoint_paused: Optional[str] = None) -> HealthResponse:
        ram_gb = self.get_ram_usage_gb()

        if ram_gb >= settings.ram_threshold_pause_gb:
            status = "paused"
        elif ram_gb >= settings.ram_threshold_resume_gb:
            status = "degraded"
        else:
            status = "ok"

        return HealthResponse(
            status=status,
            ram_gb=round(ram_gb, 2),
            active_model=self._active_model,
            queue_depth=self.get_queue_depth(),
            checkpoint_paused=checkpoint_paused,
        )


health_service = HealthService()