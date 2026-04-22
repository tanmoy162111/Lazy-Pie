import json
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from celery import shared_task
from celery.exceptions import MaxRetriesExceededError
import aiofiles

logger = logging.getLogger(__name__)


class BaseTask(shared_task):
    """Base task with retry logic and model management."""

    autoretry_for = (Exception,)
    retry_backoff = True
    retry_backoff_max = 600
    max_retries = 3

    def __init__(self):
        self._current_model: Optional[str] = None

    async def load_model(self, model_key: str) -> str:
        """Load Ollama model. Returns model name."""
        from ..ollama_client import get_ollama_client
        client = get_ollama_client()
        self._current_model = await client.load_model(model_key)
        return self._current_model

    async def unload_model(self):
        """Unload current model to free RAM."""
        if self._current_model:
            from ..ollama_client import get_ollama_client
            client = get_ollama_client()
            await client.unload_model()
            self._current_model = None

    def update_task_status(
        self,
        project_id: str,
        task_id: str,
        status: str,
        output: Optional[str] = None,
    ):
        """Update task status in tasks.json."""
        tasks_file = Path(f"{self.projects_dir}/{project_id}/tasks.json")
        if not tasks_file.exists():
            logger.warning(f"Tasks file not found: {tasks_file}")
            return

        try:
            with open(tasks_file, "r") as f:
                tasks = json.load(f)

            for task in tasks:
                if task.get("task_id") == task_id:
                    task["status"] = status
                    if output:
                        task["output"] = output
                    if status == "complete":
                        from datetime import datetime
                        task["completed_at"] = datetime.utcnow().isoformat()
                    break

            with open(tasks_file, "w") as f:
                json.dump(tasks, f, indent=2, default=str)

            logger.info(f"Task {task_id} status updated to {status}")
        except Exception as e:
            logger.error(f"Failed to update task status: {e}")

    def check_checkpoint(self, project_slug: str) -> bool:
        """Check if pipeline should pause at checkpoint."""
        checkpoints_file = Path(f"{self.projects_dir}/{project_slug}/checkpoints.json")
        if not checkpoints_file.exists():
            return False

        try:
            with open(checkpoints_file, "r") as f:
                checkpoints = json.load(f)

            for key, cp in checkpoints.items():
                if cp.get("status") == "pending":
                    logger.info(f"Pipeline paused at checkpoint: {project_slug}:{key}")
                    return True

            return False
        except Exception as e:
            logger.error(f"Failed to check checkpoint: {e}")
            return False


base_task = BaseTask()
