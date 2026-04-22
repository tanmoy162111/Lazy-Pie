"""
Agent System for Autonomous AI Company
Agents communicate, learn, and improve autonomously.
"""

from .system import agent_system, AgentSystem
from .types.messages import AgentMessage, MessageType, Priority
from .hub.hub import hub
from .registry.registry import agent_registry
from .skills.store import skill_store, Skill
from .research.research_agent import research_agent
from .improve.improvement_agent import improvement_agent

__all__ = [
    "agent_system",
    "AgentSystem",
    "AgentMessage",
    "MessageType",
    "Priority",
    "hub",
    "agent_registry",
    "skill_store",
    "Skill",
    "research_agent",
    "improvement_agent",
]