"""
Agent System API Routes
Exposes agent system functionality via REST API.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["agents"])


class CreateSkillRequest(BaseModel):
    name: str
    description: str
    instructions: str
    triggers: List[str]
    category: str = "operations"


class ImproveSkillRequest(BaseModel):
    skill_id: str
    new_instructions: str
    reason: str


class CreateProjectRequest(BaseModel):
    brief: str
    project_type: str = "general"


class QueryRequest(BaseModel):
    query: str
    context: Optional[Dict[str, Any]] = None


@router.get("/status")
async def get_system_status():
    """Get overall agent system status."""
    from agents.system import agent_system
    return agent_system.get_system_status()


@router.get("/agents")
async def list_agents():
    """List all registered agents."""
    from agents.system import agent_system
    return {"agents": agent_system.list_agents()}


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    """Get specific agent details."""
    from agents.registry.registry import agent_registry

    agent = agent_registry.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    return agent.model_dump()


@router.get("/skills")
async def list_skills():
    """List all skills."""
    from agents.system import agent_system
    return {"skills": agent_system.list_skills()}


@router.get("/skills/{skill_id}")
async def get_skill(skill_id: str):
    """Get specific skill details."""
    from agents.skills.store import skill_store

    skill = skill_store.get_skill(skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")

    return skill.model_dump()


@router.get("/skills/trigger/{trigger}")
async def get_skills_by_trigger(trigger: str):
    """Find skills matching a trigger."""
    from agents.system import agent_system
    return {"skills": agent_system.get_skill_by_trigger(trigger)}


@router.post("/skills")
async def create_skill(request: CreateSkillRequest):
    """Create a new skill."""
    from agents.system import agent_system

    result = await agent_system.create_skill(
        name=request.name,
        description=request.description,
        instructions=request.instructions,
        triggers=request.triggers,
        category=request.category,
    )

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("message", "Failed to create skill"))

    return result


@router.post("/skills/improve")
async def improve_skill(request: ImproveSkillRequest):
    """Improve an existing skill."""
    from agents.system import agent_system

    result = await agent_system.improve_skill(
        skill_id=request.skill_id,
        new_instructions=request.new_instructions,
        reason=request.reason,
    )

    if not result.get("success") and result.get("error"):
        raise HTTPException(status_code=400, detail=result.get("error"))

    return result


@router.get("/skills/performance")
async def get_skill_performance():
    """Get skill performance report."""
    from agents.skills.store import skill_store
    return skill_store.get_performance_report()


@router.post("/projects")
async def create_project(request: CreateProjectRequest):
    """Create a new project."""
    from agents.system import agent_system

    result = await agent_system.create_project(
        brief=request.brief,
        project_type=request.project_type,
    )

    return result


@router.post("/query")
async def query_system(request: QueryRequest):
    """Query the agent system."""
    from agents.system import agent_system

    result = await agent_system.query(
        query=request.query,
        context=request.context,
    )

    return result


@router.get("/research/reports")
async def get_research_reports(limit: int = 10):
    """Get recent research reports."""
    from agents.research.research_agent import research_agent

    reports = research_agent.get_recent_reports(limit)
    return {
        "reports": [
            {
                "id": r.id,
                "type": r.type,
                "topic": r.topic,
                "summary": r.summary,
                "created_at": r.created_at.isoformat(),
            }
            for r in reports
        ]
    }


@router.post("/research/run")
async def run_research(
    research_type: str,
    topic: str,
    deep: bool = False
):
    """Run on-demand research."""
    from agents.research.research_agent import research_agent
    from agents.research.research_agent import ResearchType

    try:
        rtype = ResearchType(research_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid research type: {research_type}")

    report = await research_agent.research_on_demand(
        research_type=rtype,
        topic=topic,
        deep=deep,
    )

    return {
        "id": report.id,
        "type": report.type,
        "topic": report.topic,
        "summary": report.summary,
        "recommendations": report.recommendations,
        "findings_count": len(report.findings),
    }


@router.get("/improvements/tasks")
async def get_improvement_tasks(limit: int = 50):
    """Get improvement task history."""
    from agents.improve.improvement_agent import improvement_agent

    tasks = improvement_agent.get_task_history(limit)
    return {
        "tasks": [
            {
                "id": t.id,
                "type": t.type,
                "target": t.target,
                "description": t.description,
                "priority": t.priority,
                "status": t.status,
                "created_at": t.created_at.isoformat(),
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
            }
            for t in tasks
        ],
        "pending_count": len(improvement_agent._pending_tasks),
    }


@router.get("/communication/status")
async def get_communication_status():
    """Get communication hub status."""
    from agents.hub.hub import hub
    return hub.get_statistics()


@router.get("/communication/history")
async def get_message_history(
    agent_id: Optional[str] = None,
    limit: int = 100
):
    """Get message history."""
    from agents.hub.hub import hub

    messages = hub.get_message_history(agent_id=agent_id, limit=limit)
    return {
        "messages": [
            {
                "id": m.id,
                "type": m.type,
                "sender": m.sender,
                "recipient": m.recipient,
                "content": m.content,
                "timestamp": m.timestamp.isoformat(),
            }
            for m in messages
        ]
    }


@router.get("/registry/stats")
async def get_registry_stats():
    """Get agent registry statistics."""
    from agents.registry.registry import agent_registry
    return agent_registry.get_statistics()