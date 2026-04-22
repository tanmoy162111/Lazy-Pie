"""
Marketing Task
Generates proposals, emails, and social posts.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from celery import shared_task
import httpx

logger = logging.getLogger(__name__)

MARKETING_PROMPT = """You are a marketing specialist. Generate marketing content for this project.

Project: {project_title}
Type: {project_type}
Brief: {brief}

Generate:
1. **proposal.md** - Client proposal document with:
   - Executive summary
   - Scope of work
   - Timeline
   - Investment (use $75/hour baseline)
   - Next steps

2. **email_draft.md** - Email to client with:
   - Subject line
   - Professional body
   - Call to action

3. **social_post.md** - Social media content:
   - LinkedIn post
   - Twitter/X post
   - Hashtags

Output with filenames as markdown headers."""


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
)
def generate_marketing(self, project_id: str, project_title: str, project_type: str, brief: str, projects_dir: str = "/app/projects"):
    """Generate marketing content."""
    logger.info(f"Starting marketing generation for project {project_id}")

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

        # Direct Ollama API call (sync) - using smollm2:latest
        client = httpx.Client(timeout=180)
        model_name = "smollm2:latest"
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": MARKETING_PROMPT.format(project_title=project_title, project_type=project_type, brief=brief)}],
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

        marketing_dir = Path(projects_dir) / project_id / "marketing"
        marketing_dir.mkdir(parents=True, exist_ok=True)
        (marketing_dir / "generated.md").write_text(output)

        update_status("complete", output[:1000])
        logger.info(f"Marketing generated for project {project_id}")

        return {"status": "complete", "output": output[:500]}

    except Exception as e:
        logger.error(f"Marketing generation failed: {e}")
        try:
            raise self.retry()
        except self.MaxRetriesExceededError:
            return {"status": "failed", "error": str(e)}