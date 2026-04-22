"""
Main Agent System
Orchestrates all agents, skills, and research/improvement loops.
"""

import asyncio
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

from .types.messages import MessageType, Priority, AgentMessage
from .hub.hub import hub, CommunicationHub
from .registry.registry import agent_registry, Agent, AgentStatus
from .skills.store import skill_store, Skill
from .research.research_agent import research_agent
from .improve.improvement_agent import improvement_agent

logger = logging.getLogger(__name__)


class AgentSystem:
    """
    Main orchestration system for the autonomous AI company.
    Manages agents, skills, research loops, and improvement cycles.
    """

    def __init__(self):
        self._running = False
        self._start_time: Optional[datetime] = None
        self._project_handlers: Dict[str, Any] = {}

    async def start(self):
        """Start the agent system."""
        logger.info("Agent System: Starting...")
        self._running = True
        self._start_time = datetime.utcnow()

        # Register all default agents
        agent_registry.register_default_agents()

        # Start auto-research and auto-improve loops
        asyncio.create_task(research_agent.start_auto_research())
        asyncio.create_task(improvement_agent.start_auto_improve())

        logger.info("Agent System: Started successfully")

    async def stop(self):
        """Stop the agent system."""
        logger.info("Agent System: Stopping...")
        self._running = False

        research_agent.stop_auto_research()
        improvement_agent.stop_auto_improve()

        logger.info("Agent System: Stopped")

    async def create_project(self, brief: str, project_type: str = "general") -> Dict[str, Any]:
        """Create a new project and start the pipeline."""
        project_id = f"project_{datetime.utcnow().timestamp()}"
        logger.info(f"Agent System: Creating project {project_id}")

        # Get orchestrator skill
        orchestrator_skill = skill_store.get_skill("skill-orchestrator")
        if not orchestrator_skill:
            return {"status": "error", "message": "Orchestrator skill not found"}

        # Create initial project structure
        project = {
            "id": project_id,
            "brief": brief,
            "type": project_type,
            "status": "planning",
            "created_at": datetime.utcnow().isoformat(),
            "stages": {
                "prd": {"status": "pending", "started_at": None},
                "code": {"status": "pending", "started_at": None},
                "review": {"status": "pending", "started_at": None},
                "qa": {"status": "pending", "started_at": None},
                "deploy": {"status": "pending", "started_at": None},
            }
        }

        # Assign tasks to agents
        await self._assign_project_tasks(project)

        return {"status": "success", "project_id": project_id}

    async def _assign_project_tasks(self, project: Dict[str, Any]):
        """Assign project tasks to appropriate agents."""
        # Request PRD generation
        await hub.send_message(
            sender="agent-system",
            message_type=MessageType.TASK_REQUEST,
            content={
                "task_type": "prd",
                "project_id": project["id"],
                "brief": project["brief"],
            },
            recipient="research-agent",  # Use research agent for PRD
            priority=Priority.HIGH,
        )

    async def query(self, query: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Query the agent system."""
        logger.info(f"Agent System: Query received: {query}")

        # Find matching skills
        suggestions = skill_store.suggest_skill(query, context or {})

        if suggestions:
            # Return top skill info
            top_skill = suggestions[0]
            return {
                "status": "success",
                "query": query,
                "suggested_skill": {
                    "id": top_skill.id,
                    "name": top_skill.name,
                    "description": top_skill.description,
                },
                "alternative_skills": [s.id for s in suggestions[1:4]],
            }

        return {
            "status": "no_match",
            "query": query,
            "message": "No matching skills found. Consider creating a new skill.",
        }

    def get_system_status(self) -> Dict[str, Any]:
        """Get overall system status."""
        return {
            "running": self._running,
            "uptime": (datetime.utcnow() - self._start_time).total_seconds() if self._start_time else 0,
            "agents": {
                "total": len(agent_registry.get_all_agents()),
                "idle": len(agent_registry.get_idle_agents()),
                "busy": len(agent_registry.get_agents_by_status(AgentStatus.BUSY)),
            },
            "skills": {
                "total": len(skill_store.get_all_skills()),
                "active": len(skill_store.get_active_skills()),
                "performance": skill_store.get_performance_report(),
            },
            "communication": hub.get_statistics(),
            "research": {
                "recent_reports": len(research_agent.get_recent_reports()),
            },
            "improvements": {
                "pending_tasks": len(improvement_agent._pending_tasks),
                "recent_tasks": len(improvement_agent.get_task_history()),
            },
        }

    def list_agents(self) -> List[Dict[str, Any]]:
        """List all registered agents."""
        agents = agent_registry.get_all_agents()
        return [
            {
                "id": a.id,
                "name": a.name,
                "status": a.status,
                "capabilities": a.capabilities,
                "tasks_completed": a.tasks_completed,
                "performance_score": a.performance_score,
            }
            for a in agents
        ]

    def list_skills(self) -> List[Dict[str, Any]]:
        """List all skills."""
        skills = skill_store.get_all_skills()
        return [
            {
                "id": s.id,
                "name": s.name,
                "category": s.category,
                "status": s.status,
                "version": s.version,
                "usage_count": s.usage_count,
                "success_rate": s.success_rate,
            }
            for s in skills
        ]

    async def improve_skill(
        self,
        skill_id: str,
        new_instructions: str,
        reason: str
    ) -> Dict[str, Any]:
        """Manually trigger skill improvement."""
        result = await improvement_agent.improve_on_demand(skill_id, new_instructions, reason)
        return {
            "success": result.success,
            "changes": result.changes,
            "new_version": result.new_version,
            "error": result.error,
        }

    async def create_skill(
        self,
        name: str,
        description: str,
        instructions: str,
        triggers: List[str],
        category: str = "operations"
    ) -> Dict[str, Any]:
        """Manually create a new skill."""
        from ..skills.store import SkillCategory, SkillStatus

        skill = Skill(
            id=f"skill-{name.lower().replace(' ', '-')}",
            name=name,
            description=description,
            category=SkillCategory(category),
            instructions=instructions,
            triggers=triggers,
            status=SkillStatus.ACTIVE,
        )

        created = skill_store.create_skill(skill)

        if created:
            # Notify improvement agent
            await hub.send_message(
                sender="agent-system",
                message_type=MessageType.SKILL_UPDATE,
                content={"action": "created", "skill_id": created.id},
                recipient="improver-agent",
            )

        return {
            "success": bool(created),
            "skill_id": created.id if created else None,
        }

    def get_skill_by_trigger(self, trigger: str) -> List[Dict[str, Any]]:
        """Find skills matching a trigger."""
        skills = skill_store.get_skill_by_trigger(trigger)
        return [
            {
                "id": s.id,
                "name": s.name,
                "description": s.description,
                "success_rate": s.success_rate,
                "usage_count": s.usage_count,
            }
            for s in skills
        ]


# Global system instance
agent_system = AgentSystem()