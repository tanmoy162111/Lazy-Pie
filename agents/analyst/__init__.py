# agents/analyst/__init__.py
from agents.base import BaseAgent, Task, TaskResult


class AnalystAgent(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="analyst",
            name="AI Analyst",
            role="analyst",
            department="Operations",
            session_factory=session_factory,
        )

    async def _execute(self, task: Task):
        import json
        try:
            data = json.loads(task.description)
            projects = data.get("projects", [])
        except (json.JSONDecodeError, AttributeError):
            projects = []
        return {"scored_projects": self.score_projects(projects)}

    def score_projects(self, projects: list[dict], keywords: list[str] | None = None) -> list[dict]:
        if keywords is None:
            keywords = ["python", "react", "typescript", "fastapi", "django", "vue", "node"]
        scored = []
        for p in projects:
            text = (p.get("title", "") + " " + p.get("description", "")).lower()
            score = sum(1 for kw in keywords if kw in text)
            scored.append({**p, "score": score})
        return sorted(scored, key=lambda x: x["score"], reverse=True)
