from typing import Optional
from datetime import datetime
import logging

from agents.base import BaseAgent, HierarchicalAgent, Task, TaskResult, AgentState, Priority
from config.settings import settings

logger = logging.getLogger(__name__)


ENGINEERING_PROMPT = """You are part of the Engineering department.

Your responsibilities:
- Write high-quality code
- Follow best practices
- Write tests
- Code reviews
- Document your work

Teams:
- Frontend: UI/UX, React, Vue, etc.
- Backend: APIs, Databases, Services
- DevOps: CI/CD, Infrastructure
- QA: Testing, Quality Assurance
- Security: Security audits, best practices
- Mobile: iOS, Android, React Native"""


class EngineeringDirector(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="engineering.director",
            name="Engineering Director",
            role="director",
            department="Engineering",
            model_preference=settings.model_code,
            session_factory=session_factory,
        )
        self._teams = {
            "frontend": ["engineering.frontend.lead", "engineering.frontend.senior"],
            "backend": ["engineering.backend.lead", "engineering.backend.senior"],
            "devops": ["engineering.devops.lead"],
            "qa": ["engineering.qa.lead"],
            "security": ["engineering.security.lead"],
            "mobile": ["engineering.mobile.lead"]
        }
    
    async def _execute(self, task: Task) -> dict:
        logger.info(f"Engineering Director processing: {task.title}")
        return {
            "department": "Engineering",
            "task": task.title,
            "status": "assigned",
            "teams": list(self._teams.keys())
        }


class FrontendLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="engineering.frontend.lead",
            name="Frontend Lead",
            role="lead",
            department="Engineering",
            manager_id="engineering.director",
            model_preference=settings.model_code,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {
            "team": "Frontend",
            "task": task.title,
            "component": "UI/UX"
        }


class BackendLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="engineering.backend.lead",
            name="Backend Lead",
            role="lead",
            department="Engineering",
            manager_id="engineering.director",
            model_preference=settings.model_code,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {
            "team": "Backend",
            "task": task.title,
            "component": "API/Services"
        }


class DevOpsLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="engineering.devops.lead",
            name="DevOps Lead",
            role="lead",
            department="Engineering",
            manager_id="engineering.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {
            "team": "DevOps",
            "task": task.title,
            "component": "CI/CD"
        }


class QALead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="engineering.qa.lead",
            name="QA Lead",
            role="lead",
            department="Engineering",
            manager_id="engineering.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {
            "team": "QA",
            "task": task.title,
            "component": "Testing"
        }


class SecurityLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="engineering.security.lead",
            name="Security Lead",
            role="lead",
            department="Engineering",
            manager_id="engineering.director",
            model_preference=settings.model_reasoning,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {
            "team": "Security",
            "task": task.title,
            "component": "Audits"
        }


class MobileLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="engineering.mobile.lead",
            name="Mobile Lead",
            role="lead",
            department="Engineering",
            manager_id="engineering.director",
            model_preference=settings.model_code,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {
            "team": "Mobile",
            "task": task.title,
            "component": "iOS/Android"
        }


async def create_engineering_team(session_factory=None):
    return {
        "director": EngineeringDirector(session_factory=session_factory),
        "frontend.lead": FrontendLead(session_factory=session_factory),
        "backend.lead": BackendLead(session_factory=session_factory),
        "devops.lead": DevOpsLead(session_factory=session_factory),
        "qa.lead": QALead(session_factory=session_factory),
        "security.lead": SecurityLead(session_factory=session_factory),
        "mobile.lead": MobileLead(session_factory=session_factory),
    }


if __name__ == "__main__":
    import asyncio
    
    async def main():
        team = await create_engineering_team()
        print(f"Engineering team created: {len(team)} agents")
        
        for agent_id, agent in team.items():
            print(f"  - {agent_id}: {agent.name}")
    
    asyncio.run(main())