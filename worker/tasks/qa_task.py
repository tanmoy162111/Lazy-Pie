"""
QA Test Generation Task
Uses phi4-mini to generate and run tests.
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from celery import shared_task
import httpx

logger = logging.getLogger(__name__)

TEST_PROMPT = """You are a QA engineer. Generate pytest tests for the following code and acceptance criteria.

Code:
{code}

Acceptance Criteria from PRD:
{criteria}

Generate:
1. conftest.py with fixtures
2. test_main.py with tests for each acceptance criterion
3. Use proper pytest patterns ( Arrange-Act-Assert)
4. Include setup and teardown

Output ONLY the test files in markdown code blocks."""


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=120,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=600,
)
def generate_tests(self, project_id: str, projects_dir: str = "/app/projects"):
    """Generate and run tests."""
    logger.info(f"Starting test generation for project {project_id}")

    try:
        code_dir = Path(projects_dir) / project_id / "code"
        prd_file = Path(projects_dir) / project_id / "PRD.md"

        if not code_dir.exists() or not prd_file.exists():
            return {"status": "failed", "error": "Code or PRD not found"}

        code = (code_dir / "generated.md").read_text() if (code_dir / "generated.md").exists() else ""

        prd = prd_file.read_text()
        criteria = ""
        in_ac = False
        for line in prd.split("\n"):
            if "Acceptance Criteria" in line:
                in_ac = True
            elif in_ac and line.strip().startswith(tuple([f"{i}." for i in range(1, 10)])):
                criteria += line + "\n"
            elif in_ac and line.strip() == "":
                in_ac = False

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
            "messages": [{"role": "user", "content": TEST_PROMPT.format(code=code[:4000], criteria=criteria)}],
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

        tests_dir = Path(projects_dir) / project_id / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        (tests_dir / "generated_tests.md").write_text(output)

        update_status("complete", output[:1000])
        logger.info(f"Tests generated for project {project_id}")

        return {"status": "complete", "output": output[:500]}

    except Exception as e:
        logger.error(f"Test generation failed: {e}")
        try:
            raise self.retry()
        except self.MaxRetriesExceededError:
            return {"status": "failed", "error": str(e)}