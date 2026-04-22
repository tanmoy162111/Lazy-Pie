"""
Agent Communication Types
Defines how agents communicate with each other.
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field


class MessageType(str, Enum):
    TASK_REQUEST = "task_request"
    TASK_RESPONSE = "task_response"
    TASK_RESULT = "task_result"
    QUERY = "query"
    QUERY_RESPONSE = "query_response"
    BROADCAST = "broadcast"
    HEARTBEAT = "heartbeat"
    SKILL_REQUEST = "skill_request"
    SKILL_UPDATE = "skill_update"
    RESEARCH_FINDING = "research_finding"
    IMPROVEMENT_SUGGESTION = "improvement_suggestion"


class Priority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


class AgentMessage(BaseModel):
    id: str = Field(default_factory=lambda: f"msg_{datetime.utcnow().timestamp()}")
    type: MessageType
    sender: str
    recipient: Optional[str] = None  # None = broadcast
    content: Dict[str, Any]
    priority: Priority = Priority.NORMAL
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    correlation_id: Optional[str] = None
    reply_to: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        use_enum_values = True


class TaskRequest(BaseModel):
    task_type: str
    description: str
    context: Dict[str, Any] = Field(default_factory=dict)
    required_skills: List[str] = Field(default_factory=list)
    timeout: int = 300


class TaskResponse(BaseModel):
    task_id: str
    agent_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class AgentInfo(BaseModel):
    id: str
    name: str
    description: str
    capabilities: List[str]
    skills: List[str]
    status: str = "idle"
    current_task: Optional[str] = None
    performance_metrics: Dict[str, float] = Field(default_factory=dict)
    last_active: datetime = Field(default_factory=datetime.utcnow)