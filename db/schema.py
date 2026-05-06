from contextlib import contextmanager
from datetime import UTC, datetime
from enum import StrEnum

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy import (
    Enum as SQLEnum,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker
from sqlalchemy.pool import StaticPool

Base = declarative_base()


class AgentStatus(StrEnum):
    ACTIVE = "active"
    IDLE = "idle"
    BUSY = "busy"
    ERROR = "error"


class ProjectStatus(StrEnum):
    DISCOVERED = "discovered"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ProposalStatus(StrEnum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SUBMITTED = "submitted"
    WON = "won"
    LOST = "lost"


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    head_id = Column(Integer, ForeignKey("agents.id"), nullable=True)
    parent_department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))

    head = relationship("Agent", foreign_keys=[head_id], back_populates="headed_department")
    parent = relationship("Department", remote_side=[id], back_populates="children")
    children = relationship("Department", back_populates="parent")
    agents = relationship("Agent", foreign_keys="[Agent.department_id]", back_populates="department")


class Agent(Base):
    __tablename__ = "agents"

    id = Column(Integer, primary_key=True)
    agent_id = Column(String(100), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    role = Column(String(100), nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=True)
    manager_id = Column(Integer, ForeignKey("agents.id"), nullable=True)
    skills = Column(JSON, default=list)
    model_preference = Column(String(100), nullable=True)
    status = Column(SQLEnum(AgentStatus), default=AgentStatus.IDLE)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    current_task_id = Column(Integer, ForeignKey("task_runs.id"), nullable=True)
    last_active_at = Column(DateTime, nullable=True)

    department = relationship("Department", foreign_keys=[department_id], back_populates="agents")
    manager = relationship("Agent", remote_side=[id], foreign_keys=[manager_id], back_populates="subordinates")
    subordinates = relationship("Agent", foreign_keys=[manager_id], back_populates="manager")
    headed_department = relationship("Department", foreign_keys=[Department.head_id], back_populates="head")


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True)
    title = Column(String(500), nullable=False)
    platform = Column(String(50), nullable=False)
    url = Column(String(1000), nullable=True)
    description = Column(Text, nullable=True)
    budget = Column(String(100), nullable=True)
    skills_required = Column(JSON, default=list)
    status = Column(SQLEnum(ProjectStatus), default=ProjectStatus.DISCOVERED)
    discovered_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    proposals = relationship("Proposal", back_populates="project")


class Proposal(Base):
    __tablename__ = "proposals"

    id = Column(Integer, primary_key=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    content = Column(Text, nullable=False)
    status = Column(SQLEnum(ProposalStatus), default=ProposalStatus.DRAFT)
    submitted_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    project = relationship("Project", back_populates="proposals")


class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    acquired_by = Column(Integer, ForeignKey("agents.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))

    acquired_by_agent = relationship("Agent", foreign_keys=[acquired_by])


class LearningLog(Base):
    __tablename__ = "learning_logs"

    id = Column(Integer, primary_key=True)
    agent_id = Column(String(100), nullable=False)
    feedback = Column(Text, nullable=False)
    improvement = Column(Text, nullable=True)
    score = Column(Float, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC))


class DirectiveRecord(Base):
    __tablename__ = "directives"

    id = Column(Integer, primary_key=True)
    content = Column(Text, nullable=False)
    source = Column(String(50), nullable=False)
    status = Column(String(50), default="pending")
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    completed_at = Column(DateTime, nullable=True)


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    sender_id = Column(String(100), nullable=False)
    recipient_id = Column(String(100), nullable=False)
    message_type = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    context = Column(JSON, default=dict)
    priority = Column(String(20), default="normal")
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC))
    read_at = Column(DateTime, nullable=True)


class AgentEvent(Base):
    __tablename__ = "agent_events"

    id = Column(Integer, primary_key=True)
    agent_id = Column(String(100), nullable=False, index=True)
    event_type = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    event_metadata = Column("metadata", JSON, default=dict)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC), index=True)


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"
    __table_args__ = (
        Index("ix_workflow_runs_state", "state"),
        CheckConstraint(
            "state IN ('PENDING','RUNNING','COMPLETED','FAILED','AWAITING_APPROVAL','CANCELLED','RETRY')",
            name="ck_workflow_runs_state",
        ),
    )

    id = Column(Integer, primary_key=True)
    workflow_type = Column(String(100), nullable=False)
    state = Column(String(30), nullable=False, default="PENDING")
    current_step = Column(String(100), nullable=True)
    context_json = Column(Text, default="{}")
    triggered_by = Column(String(100), nullable=False, default="board")
    parent_run_id = Column(Integer, ForeignKey("workflow_runs.id"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    updated_at = Column(DateTime, default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))
    scheduled_at = Column(DateTime, nullable=True)
    timeout_at = Column(DateTime, nullable=True)
    approval_deadline = Column(DateTime, nullable=True)
    escalation_notified = Column(Boolean, default=False)

    tasks = relationship("TaskRun", back_populates="workflow", cascade="all, delete-orphan")
    signals = relationship("WorkflowSignal", back_populates="workflow", cascade="all, delete-orphan")


class TaskRun(Base):
    __tablename__ = "task_runs"
    __table_args__ = (
        Index("ix_task_runs_state_heartbeat", "state", "worker_heartbeat"),
        Index("ix_task_runs_workflow_state", "workflow_run_id", "state"),
    )

    id = Column(Integer, primary_key=True)
    workflow_run_id = Column(Integer, ForeignKey("workflow_runs.id"), nullable=False)
    task_name = Column(String(200), nullable=False)
    assignee_id = Column(String(100), nullable=False)
    state = Column(String(20), nullable=False, default="PENDING")
    attempt_number = Column(Integer, default=0)
    max_attempts = Column(Integer, default=3)
    backoff_base = Column(Float, default=2.0)
    scheduled_at = Column(DateTime, nullable=True)
    worker_heartbeat = Column(DateTime, nullable=True)
    worker_id = Column(String(100), nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    result_json = Column(Text, nullable=True)
    error_text = Column(Text, nullable=True)
    idempotency_key = Column(String(200), nullable=False, unique=True)

    workflow = relationship("WorkflowRun", back_populates="tasks")


class WorkflowSignal(Base):
    __tablename__ = "workflow_signals"

    id = Column(Integer, primary_key=True)
    workflow_run_id = Column(Integer, ForeignKey("workflow_runs.id"), nullable=False)
    signal_type = Column(String(50), nullable=False)
    gate_id = Column(String(200), nullable=False, unique=True)
    payload_json = Column(Text, nullable=True)
    created_by = Column(String(100), nullable=False, default="system")
    created_at = Column(DateTime, default=lambda: datetime.now(UTC))
    consumed_at = Column(DateTime, nullable=True)

    workflow = relationship("WorkflowRun", back_populates="signals")


def get_engine(db_path: str = "lazy_pie.db"):
    if db_path == ":memory:":
        # StaticPool keeps a single connection so all sessions share the same
        # in-memory database (required for SQLite :memory: in tests).
        engine = create_engine(
            "sqlite:///:memory:",
            echo=False,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        engine = create_engine(
            f"sqlite:///{db_path}",
            echo=False,
            connect_args={"check_same_thread": False},
            pool_size=1,
            max_overflow=0,
        )

    @event.listens_for(engine, "connect")
    def set_pragmas(dbapi_conn, _):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA busy_timeout = 5000")
        cursor.execute("PRAGMA synchronous = NORMAL")
        cursor.close()

    return engine


def init_db(engine=None, db_path: str = "lazy_pie.db"):
    if engine is None:
        engine = get_engine(db_path)
    Base.metadata.create_all(engine)
    with engine.connect() as conn:
        conn.execute(__import__("sqlalchemy").text("PRAGMA journal_mode=WAL"))
    return engine


def get_session(engine=None, db_path: str = "lazy_pie.db"):
    if engine is None:
        engine = get_engine(db_path)
    session = sessionmaker(bind=engine)
    return session()


@contextmanager
def db_session(session_factory):
    session = session_factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def prune_agent_events(session_factory, max_rows: int = 1000) -> None:
    with db_session(session_factory) as session:
        total = session.query(AgentEvent).count()
        if total <= max_rows:
            return
        cutoff_id = (
            session.query(AgentEvent.id)
            .order_by(AgentEvent.id.desc())
            .offset(max_rows)
            .limit(1)
            .scalar()
        )
        if cutoff_id is not None:
            session.query(AgentEvent).filter(AgentEvent.id <= cutoff_id).delete()


if __name__ == "__main__":
    import sys
    db_path = sys.argv[1] if len(sys.argv) > 1 else "lazy_pie.db"
    engine = init_db(db_path=db_path)
    print(f"Database initialized: {db_path}")
