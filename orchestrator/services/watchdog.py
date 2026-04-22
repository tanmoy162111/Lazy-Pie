"""
RAM Watchdog Service
Monitors RAM usage and pauses/resumes Celery queue.
"""

import psutil
import logging
import asyncio
from typing import Optional, Callable

logger = logging.getLogger(__name__)


class RAMWatchdog:
    """Monitors RAM and controls task queue."""

    def __init__(
        self,
        pause_threshold_gb: float = 4.0,
        resume_threshold_gb: float = 2.5,
        check_interval: int = 30,
    ):
        self.pause_threshold_gb = pause_threshold_gb
        self.resume_threshold_gb = resume_threshold_gb
        self.check_interval = check_interval
        self._is_paused = False
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def start(self):
        """Start the watchdog."""
        if self._running:
            return

        self._running = True
        self._task = asyncio.create_task(self._monitor_loop())
        logger.info(f"RAM Watchdog started (pause: {self.pause_threshold_gb}GB, resume: {self.resume_threshold_gb}GB)")

    async def stop(self):
        """Stop the watchdog."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("RAM Watchdog stopped")

    async def _monitor_loop(self):
        """Main monitoring loop."""
        while self._running:
            try:
                await self._check_ram()
            except Exception as e:
                logger.error(f"RAM check error: {e}")
            await asyncio.sleep(self.check_interval)

    async def _check_ram(self):
        """Check RAM and control queue."""
        ram_gb = psutil.virtual_memory().used / (1024 ** 3)
        total_gb = psutil.virtual_memory().total / (1024 ** 3)

        if ram_gb >= self.pause_threshold_gb and not self._is_paused:
            await self._pause_queue()
            logger.warning(f"RAM {ram_gb:.1f}GB >= {self.pause_threshold_gb}GB - Queue PAUSED")

        elif ram_gb <= self.resume_threshold_gb and self._is_paused:
            await self._resume_queue()
            logger.info(f"RAM {ram_gb:.1f}GB <= {self.resume_threshold_gb}GB - Queue RESUMED")

    async def _pause_queue(self):
        """Pause the Celery queue."""
        try:
            from celery import Celery
            from ..config import settings

            app = Celery("solo-ai")
            app.config_from_object({"broker_url": settings.celery_broker_url})

            app.control.pause()
            self._is_paused = True

            logger.info("Celery queue paused")
        except Exception as e:
            logger.error(f"Failed to pause queue: {e}")

    async def _resume_queue(self):
        """Resume the Celery queue."""
        try:
            from celery import Celery
            from ..config import settings

            app = Celery("solo-ai")
            app.config_from_object({"broker_url": settings.celery_broker_url})

            app.control.resume()
            self._is_paused = False

            logger.info("Celery queue resumed")
        except Exception as e:
            logger.error(f"Failed to resume queue: {e}")

    def get_status(self) -> dict:
        """Get watchdog status."""
        ram_gb = psutil.virtual_memory().used / (1024 ** 3)
        return {
            "running": self._running,
            "is_paused": self._is_paused,
            "ram_used_gb": round(ram_gb, 2),
            "ram_total_gb": round(psutil.virtual_memory().total / (1024 ** 3), 2),
            "pause_threshold_gb": self.pause_threshold_gb,
            "resume_threshold_gb": self.resume_threshold_gb,
        }


watchdog = RAMWatchdog()
