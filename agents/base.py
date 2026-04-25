from pydantic import BaseModel, Field
from typing import Optional, Literal, Any
from datetime import datetime, UTC
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class AgentType(str, Enum):
    CEO = "ceo"
    C_SUITE = "c_suite"
    DIRECTOR = "director"
    MANAGER = "manager"
    SENIOR = "senior"
    MID = "mid"
    JUNIOR = "junior"


class AgentState(str, Enum):
    IDLE = "idle"
    ACTIVE = "active"
    BUSY = "busy"
    ERROR = "error"


class Priority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Directive(BaseModel):
    id: int
    content: str
    source: str = "board"
    status: Literal["pending", "in_progress", "completed", "cancelled"] = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: Optional[datetime] = None


class Task(BaseModel):
    id: int
    title: str
    description: str
    assignee: Optional[str] = None
    status: Literal["pending", "in_progress", "completed"] = "pending"
    priority: Priority = Priority.NORMAL
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class StatusReport(BaseModel):
    agent_id: str
    status: AgentState
    message: str
    tasks_completed: int = 0
    tasks_pending: int = 0
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class TaskResult(BaseModel):
    task_id: int
    success: bool
    output: Optional[Any] = None
    error: Optional[str] = None
    completed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Feedback(BaseModel):
    agent_id: str
    content: str
    score: float = Field(ge=0.0, le=1.0)
    source: str
    category: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class DepartmentReport(BaseModel):
    department: str
    head_id: str
    status: AgentState
    tasks_completed: int = 0
    tasks_pending: int = 0
    issues: list[str] = []
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class BaseAgent:
    def __init__(
        self,
        agent_id: str,
        name: str,
        role: str,
        department: Optional[str] = None,
        manager_id: Optional[str] = None,
        model_preference: Optional[str] = None,
        session_factory=None,
    ):
        self.agent_id = agent_id
        self.name = name
        self.role = role
        self.department = department
        self.manager_id = manager_id
        self.model_preference = model_preference
        self._session_factory = session_factory
        self.state = AgentState.IDLE
        self.current_task: Optional[Task] = None
        self.subordinates: list[str] = []
        self.skills: list[str] = []
        self._history: list[dict] = []
        
        logger.info(f"Agent initialized: {agent_id} - {name} ({role})")
    
    async def _persist_state(self, new_state: "AgentState") -> None:
        if not self._session_factory:
            return
        from db.schema import Agent as AgentRow, AgentEvent, AgentStatus, db_session
        status_map = {
            AgentState.IDLE: AgentStatus.IDLE,
            AgentState.ACTIVE: AgentStatus.ACTIVE,
            AgentState.BUSY: AgentStatus.BUSY,
            AgentState.ERROR: AgentStatus.ERROR,
        }
        db_status = status_map.get(new_state, AgentStatus.IDLE)
        try:
            with db_session(self._session_factory) as session:
                row = session.query(AgentRow).filter_by(agent_id=self.agent_id).first()
                if row:
                    row.status = db_status
                    row.last_active_at = datetime.now(UTC)
                session.add(AgentEvent(
                    agent_id=self.agent_id,
                    event_type="state_change",
                    message=f"{new_state.value}",
                    event_metadata={"task_id": self.current_task.id if self.current_task else None},
                ))
        except Exception as e:
            logger.warning(f"_persist_state failed for {self.agent_id}: {e}")

    async def receive_directive(self, directive: Directive) -> bool:
        logger.info(f"{self.agent_id} received directive: {directive.content}")
        self._history.append({
            "type": "directive",
            "directive_id": directive.id,
            "content": directive.content,
            "timestamp": datetime.now(UTC).isoformat()
        })
        return True
    
    async def execute_task(self, task: Task) -> TaskResult:
        self.state = AgentState.BUSY
        self.current_task = task
        await self._persist_state(AgentState.BUSY)

        logger.info(f"{self.agent_id} executing task: {task.title}")

        try:
            result = await self._execute(task)
            self.state = AgentState.IDLE
            self.current_task = None
            await self._persist_state(AgentState.IDLE)

            self._history.append({
                "type": "task",
                "task_id": task.id,
                "status": "completed",
                "timestamp": datetime.now(UTC).isoformat()
            })

            return TaskResult(task_id=task.id, success=True, output=result)
        except Exception as e:
            self.state = AgentState.ERROR
            self.current_task = None
            await self._persist_state(AgentState.ERROR)

            logger.error(f"{self.agent_id} task failed: {e}")

            return TaskResult(task_id=task.id, success=False, error=str(e))
    
    async def _execute(self, task: Task) -> Any:
        raise NotImplementedError("Subclasses must implement _execute")
    
    async def report_status(self) -> StatusReport:
        return StatusReport(
            agent_id=self.agent_id,
            status=self.state,
            message=f"Currently {self.state.value}",
            tasks_pending=1 if self.current_task else 0
        )
    
    async def learn(self, feedback: Feedback) -> bool:
        logger.info(f"{self.agent_id} received feedback: {feedback.score}")
        
        self._history.append({
            "type": "feedback",
            "score": feedback.score,
            "content": feedback.content,
            "timestamp": datetime.now(UTC).isoformat()
        })
        
        return True
    
    def add_subordinate(self, agent_id: str):
        if agent_id not in self.subordinates:
            self.subordinates.append(agent_id)
    
    def get_history(self) -> list[dict]:
        return self._history.copy()
    
    def __repr__(self) -> str:
        return f"<BaseAgent {self.agent_id}: {self.name} ({self.role})>"


class HierarchicalAgent(BaseAgent):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.reports: list[str] = []
    
    def add_report(self, agent_id: str):
        if agent_id not in self.reports:
            self.reports.append(agent_id)
    
    async def aggregate_reports(self) -> DepartmentReport:
        return DepartmentReport(
            department=self.department or "unknown",
            head_id=self.agent_id,
            status=self.state,
            tasks_completed=len([s for s in self.reports if s]),
            tasks_pending=len(self.reports)
        )


def create_agent(
    agent_id: str,
    name: str,
    role: str,
    department: Optional[str] = None,
    manager_id: Optional[str] = None
) -> BaseAgent:
    if role in ["ceo", "cto", "cfo", "cro"]:
        return HierarchicalAgent(
            agent_id=agent_id,
            name=name,
            role=role,
            department=department,
            manager_id=manager_id,
            model_preference="gemma4:e2b"
        )
    
    return BaseAgent(
        agent_id=agent_id,
        name=name,
        role=role,
        department=department,
        manager_id=manager_id
    )


if __name__ == "__main__":
    agent = create_agent(
        agent_id="ceo",
        name="AI CEO",
        role="ceo"
    )
    print(agent)