"""
Code Review Task
Uses qwen2.5:3b to review generated code.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from celery import shared_task
import httpx

logger = logging.getLogger(__name__)

REVIEW_PROMPT = """You are a senior code reviewer. Review the following code for:
1. Bugs and security issues
2. Code style and best practices
3. Missing error handling
4. Potential performance issues
5. Missing tests

Code to review:
{code}

Provide a detailed review in markdown format with:
- Critical issues (must fix)
- Warnings (should fix)
- Suggestions (nice to have)
- Overall assessment"""


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
)
def review_code(self, project_id: str, projects_dir: str = "/app/projects"):
    """Review generated code."""
    logger.info(f"Starting code review for project {project_id}")

    try:
        code_dir = Path(projects_dir) / project_id / "code"
        if not code_dir.exists():
            return {"status": "failed", "error": "Code not found"}

        generated_file = code_dir / "generated.md"
        if not generated_file.exists():
            return {"status": "failed", "error": "Generated code not found"}

        code = generated_file.read_text()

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
        model_name = "qwen2.5:3b"
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": REVIEW_PROMPT.format(code=code[:8000])}],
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

        logs_dir = Path(projects_dir) / project_id / "logs"
        logs_dir.mkdir(parents=True, exist_ok=True)
        (logs_dir / "review.md").write_text(output)

        update_status("complete", output[:1000])
        logger.info(f"Code reviewed for project {project_id}")

        return {"status": "complete", "output": output[:500]}

    except Exception as e:
        logger.error(f"Code review failed: {e}")
        try:
            raise self.retry()
        except self.MaxRetriesExceededError:
            return {"status": "failed", "error": str(e)}