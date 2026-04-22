"""
Agent Registry
Tracks all registered agents and their capabilities.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from pydantic import BaseModel, Field
from enum import Enum

logger = logging.getLogger(__name__)


class AgentStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    PAUSED = "paused"
    OFFLINE = "offline"
    ERROR = "error"


class Agent(BaseModel):
    id: str
    name: str
    description: str
    capabilities: List[str] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    status: AgentStatus = AgentStatus.IDLE
    current_task: Optional[str] = None
    current_project: Optional[str] = None
    performance_score: float = 0.0
    tasks_completed: int = 0
    tasks_failed: int = 0
    last_heartbeat: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    model: str = "phi4-mini"
    config: Dict[str, Any] = Field(default_factory=dict)


class AgentRegistry:
    """
    Registry for all agents in the system.
    Agents register themselves and update their status.
    """

    def __init__(self, base_path: str = "./agents/registry"):
        self.base_path = Path(base_path)
        self.registry_file = self.base_path / "agents.json"
        self._agents: Dict[str, Agent] = {}
        self._heartbeat_timeout = timedelta(minutes=5)
        self._load()

    def _load(self):
        """Load registry from disk."""
        if self.registry_file.exists():
            try:
                data = json.loads(self.registry_file.read_text())
                for agent_data in data.get("agents", []):
                    agent = Agent(**agent_data)
                    self._agents[agent.id] = agent
                logger.info(f"Loaded {len(self._agents)} agents from registry")
            except Exception as e:
                logger.error(f"Failed to load agent registry: {e}")

    def _save(self):
        """Save registry to disk."""
        self.base_path.mkdir(parents=True, exist_ok=True)
        data = {
            "updated_at": datetime.utcnow().isoformat(),
            "agents": [agent.model_dump() for agent in self._agents.values()]
        }
        self.registry_file.write_text(json.dumps(data, indent=2, default=str))

    def register_agent(self, agent: Agent) -> Agent:
        """Register a new agent or update existing."""
        existing = self._agents.get(agent.id)
        if existing:
            agent.tasks_completed = existing.tasks_completed
            agent.tasks_failed = existing.tasks_failed

        agent.last_heartbeat = datetime.utcnow()
        self._agents[agent.id] = agent
        self._save()
        logger.info(f"Registered agent: {agent.name} ({agent.id})")
        return agent

    def unregister_agent(self, agent_id: str) -> bool:
        """Unregister an agent."""
        if agent_id in self._agents:
            del self._agents[agent_id]
            self._save()
            logger.info(f"Unregistered agent: {agent_id}")
            return True
        return False

    def get_agent(self, agent_id: str) -> Optional[Agent]:
        """Get agent by ID."""
        return self._agents.get(agent_id)

    def get_agent_by_name(self, name: str) -> Optional[Agent]:
        """Get agent by name (case-insensitive)."""
        for agent in self._agents.values():
            if agent.name.lower() == name.lower():
                return agent
        return None

    def get_all_agents(self) -> List[Agent]:
        """Get all registered agents."""
        return list(self._agents.values())

    def get_agents_by_status(self, status: AgentStatus) -> List[Agent]:
        """Get agents by status."""
        return [a for a in self._agents.values() if a.status == status]

    def get_idle_agents(self) -> List[Agent]:
        """Get all idle agents."""
        return self.get_agents_by_status(AgentStatus.IDLE)

    def get_available_agents(self, capability: str) -> List[Agent]:
        """Get agents that can perform a capability."""
        return [
            a for a in self._agents.values()
            if a.status == AgentStatus.IDLE and capability in a.capabilities
        ]

    def heartbeat(self, agent_id: str) -> bool:
        """Update agent heartbeat."""
        if agent_id not in self._agents:
            return False

        self._agents[agent_id].last_heartbeat = datetime.utcnow()
        self._save()
        return True

    def update_status(self, agent_id: str, status: AgentStatus, task: Optional[str] = None):
        """Update agent status."""
        if agent_id not in self._agents:
            return False

        agent = self._agents[agent_id]
        agent.status = status
        agent.last_heartbeat = datetime.utcnow()

        if task:
            agent.current_task = task
        elif status == AgentStatus.IDLE:
            agent.current_task = None

        self._save()
        return True

    def mark_task_complete(self, agent_id: str, success: bool = True):
        """Mark task as completed for an agent."""
        if agent_id not in self._agents:
            return False

        agent = self._agents[agent_id]
        if success:
            agent.tasks_completed += 1
        else:
            agent.tasks_failed += 1

        agent.status = AgentStatus.IDLE
        agent.current_task = None
        agent.last_heartbeat = datetime.utcnow()

        # Update performance score
        total = agent.tasks_completed + agent.tasks_failed
        if total > 0:
            agent.performance_score = agent.tasks_completed / total

        self._save()
        return True

    def check_timeout(self) -> List[str]:
        """Check for timed-out agents."""
        timed_out = []
        now = datetime.utcnow()

        for agent_id, agent in self._agents.items():
            if now - agent.last_heartbeat > self._heartbeat_timeout:
                if agent.status == AgentStatus.BUSY:
                    timed_out.append(agent_id)

        return timed_out

    def cleanup_offline_agents(self) -> int:
        """Remove agents that have been offline too long."""
        timed_out = self.check_timeout()
        count = 0

        for agent_id in timed_out:
            self._agents[agent_id].status = AgentStatus.OFFLINE
            count += 1

        if count > 0:
            self._save()

        return count

    def get_statistics(self) -> Dict[str, Any]:
        """Get registry statistics."""
        total = len(self._agents)
        idle = len([a for a in self._agents.values() if a.status == AgentStatus.IDLE])
        busy = len([a for a in self._agents.values() if a.status == AgentStatus.BUSY])

        total_completed = sum(a.tasks_completed for a in self._agents.values())
        total_failed = sum(a.tasks_failed for a in self._agents.values())

        return {
            "total_agents": total,
            "idle_agents": idle,
            "busy_agents": busy,
            "total_tasks_completed": total_completed,
            "total_tasks_failed": total_failed,
            "overall_success_rate": total_completed / max(total_completed + total_failed, 1),
        }

    def register_default_agents(self):
        """Register default system agents."""
        default_agents = [
            Agent(
                id="orchestrator-agent",
                name="Orchestrator",
                description="Main coordinator - manages workflow and assigns tasks",
                capabilities=["coordinate", "plan", "delegate", "report"],
                skills=["skill-orchestrator"],
                model="phi4-mini",
            ),
            Agent(
                id="coder-agent",
                name="Coder",
                description="Generates and implements code from specifications",
                capabilities=["generate_code", "implement", "write_tests"],
                skills=["skill-coder"],
                model="qwen2.5:3b",
            ),
            Agent(
                id="reviewer-agent",
                name="Reviewer",
                description="Reviews code for quality, bugs, and security",
                capabilities=["review", "audit", "test"],
                skills=["skill-reviewer"],
                model="qwen2.5:3b",
            ),
            Agent(
                id="research-agent",
                name="Researcher",
                description="Researches technologies, markets, and opportunities",
                capabilities=["research", "analyze", "find_opportunities"],
                skills=["skill-researcher"],
                model="phi4-mini",
            ),
            Agent(
                id="improver-agent",
                name="Improver",
                description="Improves skills and optimizes performance",
                capabilities=["improve", "optimize", "test", "deploy"],
                skills=["skill-improver"],
                model="phi4-mini",
            ),
            Agent(
                id="marketing-agent",
                name="Marketing",
                description="Creates proposals, social content, and client communications",
                capabilities=["proposal", "marketing", "outreach"],
                skills=["skill-marketing"],
                model="smollm2:latest",
            ),
        ]

        for agent in default_agents:
            if self.get_agent(agent.id) is None:
                self.register_agent(agent)


# Global registry instance
agent_registry = AgentRegistry()

# Auto-register default agents
agent_registry.register_default_agents()