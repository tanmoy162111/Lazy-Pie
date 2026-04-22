"""
DevOps Task
Generates Dockerfile and GitHub Actions CI workflow.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from celery import shared_task
import httpx

logger = logging.getLogger(__name__)

DEVOPS_PROMPT = """You are a DevOps engineer. Generate deployment files for the following project.

Project Type: {project_type}
Stack: {stack}

Generate:
1. Dockerfile - proper multi-stage build for the project type
2. .github/workflows/ci.yml - GitHub Actions workflow with:
   - pytest on push/PR
   - ruff linting
   - Docker build
3. docker-compose.yml if needed

Output the files in markdown code blocks with filenames as headers."""


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
)
def generate_devops(self, project_id: str, project_type: str, projects_dir: str = "/app/projects"):
    """Generate DevOps files."""
    logger.info(f"Starting DevOps generation for project {project_id}")

    try:
        def update_status(status, output=None):
            tasks_file = Path(projects_dir) / project_id / "tasks.json"
            if tasks_file.exists():
                with open(tasks_file, "r") as f:
                    tasks = json.load(f)
                for task in tasks:
                    if task.get("task_id") == self.request.id:
                        task["status"] = status
                        if output:
                            task["output"] = output
                        if status == "complete":
                            task["completed_at"] = datetime.utcnow().isoformat()
                        break
                with open(tasks_file, "w") as f:
                    json.dump(tasks, f, indent=2, default=str)

        update_status("in_progress")

        # Direct Ollama API call (sync)
        client = httpx.Client(timeout=180)
        model_name = "phi4-mini:latest"
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": DEVOPS_PROMPT.format(project_type=project_type, stack="Python/FastAPI")}],
            "stream": False,
        }
        response = client.post("http://host.docker.internal:11434/api/chat", json=payload)
        client.close()

        if response.status_code == 200:
            result = response.json()
            output = result.get("message", {}).get("content", "")
        else:
            output = ""
            logger.error(f"Ollama request failed: {response.status_code}")

        output_dir = Path(projects_dir) / project_id / "code"
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "devops.md").write_text(output)

        update_status("complete", output[:1000])
        logger.info(f"DevOps files generated for project {project_id}")

        return {"status": "complete", "output": output[:500]}

    except Exception as e:
        logger.error(f"DevOps generation failed: {e}")
        try:
            raise self.retry()
        except self.MaxRetriesExceededError:
            return {"status": "failed", "error": str(e)}