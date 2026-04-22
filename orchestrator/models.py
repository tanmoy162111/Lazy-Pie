from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class TaskType(str, Enum):
    PRD = "prd"
    CODE_WRITE = "code_write"
    CODE_REVIEW = "code_review"
    QA = "qa"
    DEVOPS = "devops"
    MARKETING = "marketing"


class ModelKey(str, Enum):
    QWEN3 = "qwen3"
    PHI4MINI = "phi4mini"
    SMOLLM3 = "smollm3"
    # Claude removed - local models only for now


class TaskStatus(str, Enum):
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    COMPLETE = "complete"
    FAILED = "failed"


class Task(BaseModel):
    task_id: str
    task_type: TaskType
    model_key: ModelKey
    project_id: str
    status: TaskStatus = TaskStatus.QUEUED
    input: str
    output: Optional[str] = None
    retries: int = 0
    created_at: datetime
    completed_at: Optional[datetime] = None


class ProjectStatus(str, Enum):
    BRIEFING = "briefing"
    SCOPING = "scoping"
    BUILDING = "building"
    TESTING = "testing"
    DEPLOYING = "deploying"
    MARKETING = "marketing"
    COMPLETE = "complete"


class ProjectType(str, Enum):
    WEB_APP = "web_app"
    API = "api"
    CLI = "cli"
    SAAS = "saas"


class Project(BaseModel):
    project_id: str
    slug: str
    title: str
    type: ProjectType
    brief_text: str
    confirmed_at: Optional[datetime] = None
    status: ProjectStatus = ProjectStatus.BRIEFING


class CheckpointStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Checkpoint(BaseModel):
    status: CheckpointStatus = CheckpointStatus.PENDING
    approved_at: Optional[datetime] = None
    rejected_reason: Optional[str] = None


class Checkpoints(BaseModel):
    brief: Checkpoint = Checkpoint()
    deploy: Checkpoint = Checkpoint()
    marketing: Checkpoint = Checkpoint()


class HealthResponse(BaseModel):
    status: str
    ram_gb: float
    active_model: Optional[str]
    queue_depth: int
    checkpoint_paused: Optional[str] = None


class ProjectCreateRequest(BaseModel):
    title: str
    type: ProjectType
    brief_text: str


class ApprovalRequest(BaseModel):
    approved: bool
    reason: Optional[str] = None
