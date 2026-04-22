"""
Code Generation Task
Uses qwen2.5:3b to generate code from PRD.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from celery import shared_task
import httpx

logger = logging.getLogger(__name__)

CODE_PROMPT = """You are a senior software engineer. Generate code from the following PRD.

PRD:
{prd}

Project Type: {project_type}

Generate complete, working code. Include:
1. All necessary files (main app, models, routes, etc.)
2. Proper imports and dependencies
3. Configuration files (requirements.txt, .env.example)
4. README with setup instructions

Output the file structure and contents. Use markdown code blocks for each file."""


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=180,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
)
def generate_code(self, project_id: str, project_type: str, projects_dir: str = "/app/projects"):
    """Generate code from PRD."""
    logger.info(f"Starting code generation for project {project_id}")

    try:
        prd_file = Path(projects_dir) / project_id / "PRD.md"
        if not prd_file.exists():
            return {"status": "failed", "error": "PRD not found"}

        prd = prd_file.read_text()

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
            "messages": [{"role": "user", "content": CODE_PROMPT.format(prd=prd, project_type=project_type)}],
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
        (output_dir / "generated.md").write_text(output)

        update_status("complete", output[:1000])
        logger.info(f"Code generated for project {project_id}")

        return {"status": "complete", "output": output[:500]}

    except Exception as e:
        logger.error(f"Code generation failed: {e}")
        try:
            raise self.retry()
        except self.MaxRetriesExceededError:
            return {"status": "failed", "error": str(e)}