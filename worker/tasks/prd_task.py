"""
PRD Generation Task
Uses phi4-mini to generate PRD from project brief.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from celery import shared_task
import httpx

logger = logging.getLogger(__name__)

PRD_PROMPT = """You are a senior product manager. Generate a Product Requirements Document (PRD) from the following brief.

Brief: {brief}

Generate a PRD with these sections:
1. Problem Statement - What problem exists and who experiences it
2. Goals (3 measurable goals)
3. Non-Goals (what's out of scope)
4. User Stories - As a [user], I want to [action] so that [benefit]
5. Functional Requirements (numbered list)
6. Non-Functional Requirements (performance, security, etc.)
7. Technical Approach (stack, agents, models)
8. Acceptance Criteria (numbered, testable)

Output ONLY the PRD in markdown format. No explanations."""


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
)
def generate_prd(self, project_id: str, brief: str, projects_dir: str = "/app/projects"):
    """Generate PRD from brief."""
    logger.info(f"Starting PRD generation for project {project_id}")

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
            "messages": [{"role": "user", "content": PRD_PROMPT.format(brief=brief)}],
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

        prd_file = Path(projects_dir) / project_id / "PRD.md"
        prd_file.parent.mkdir(parents=True, exist_ok=True)
        prd_file.write_text(output)

        update_status("complete", output)
        logger.info(f"PRD generated for project {project_id}")

        return {"status": "complete", "output": output}

    except Exception as e:
        logger.error(f"PRD generation failed: {e}")
        try:
            raise self.retry()
        except self.MaxRetriesExceededError:
            return {"status": "failed", "error": str(e)}