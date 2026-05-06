"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-05-06

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create all tables (checkfirst=True so existing installs are unaffected)."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())

    if "departments" not in existing:
        op.create_table(
            "departments",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(100), nullable=False, unique=True),
            sa.Column("head_id", sa.Integer(), sa.ForeignKey("agents.id"), nullable=True),
            sa.Column("parent_department_id", sa.Integer(), sa.ForeignKey("departments.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
        )

    if "agents" not in existing:
        op.create_table(
            "agents",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("agent_id", sa.String(100), nullable=False, unique=True),
            sa.Column("name", sa.String(200), nullable=False),
            sa.Column("role", sa.String(100), nullable=False),
            sa.Column("department_id", sa.Integer(), sa.ForeignKey("departments.id"), nullable=True),
            sa.Column("manager_id", sa.Integer(), sa.ForeignKey("agents.id"), nullable=True),
            sa.Column("skills", sa.JSON(), nullable=True),
            sa.Column("model_preference", sa.String(100), nullable=True),
            sa.Column("status", sa.String(20), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.Column("current_task_id", sa.Integer(), nullable=True),
            sa.Column("last_active_at", sa.DateTime(), nullable=True),
        )

    if "projects" not in existing:
        op.create_table(
            "projects",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("title", sa.String(500), nullable=False),
            sa.Column("platform", sa.String(50), nullable=False),
            sa.Column("url", sa.String(1000), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("budget", sa.String(100), nullable=True),
            sa.Column("skills_required", sa.JSON(), nullable=True),
            sa.Column("status", sa.String(30), nullable=True),
            sa.Column("discovered_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
        )

    if "proposals" not in existing:
        op.create_table(
            "proposals",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("project_id", sa.Integer(), sa.ForeignKey("projects.id"), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("status", sa.String(30), nullable=True),
            sa.Column("submitted_at", sa.DateTime(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
        )

    if "skills" not in existing:
        op.create_table(
            "skills",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("name", sa.String(200), nullable=False, unique=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("category", sa.String(100), nullable=True),
            sa.Column("acquired_by", sa.Integer(), sa.ForeignKey("agents.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
        )

    if "learning_logs" not in existing:
        op.create_table(
            "learning_logs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("agent_id", sa.String(100), nullable=False),
            sa.Column("feedback", sa.Text(), nullable=False),
            sa.Column("improvement", sa.Text(), nullable=True),
            sa.Column("score", sa.Float(), nullable=True),
            sa.Column("timestamp", sa.DateTime(), nullable=True),
        )

    if "directives" not in existing:
        op.create_table(
            "directives",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("source", sa.String(50), nullable=False),
            sa.Column("status", sa.String(50), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
        )

    if "messages" not in existing:
        op.create_table(
            "messages",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("sender_id", sa.String(100), nullable=False),
            sa.Column("recipient_id", sa.String(100), nullable=False),
            sa.Column("message_type", sa.String(50), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("context", sa.JSON(), nullable=True),
            sa.Column("priority", sa.String(20), nullable=True),
            sa.Column("timestamp", sa.DateTime(), nullable=True),
            sa.Column("read_at", sa.DateTime(), nullable=True),
        )

    if "agent_events" not in existing:
        op.create_table(
            "agent_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("agent_id", sa.String(100), nullable=False, index=True),
            sa.Column("event_type", sa.String(50), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("metadata", sa.JSON(), nullable=True),
            sa.Column("timestamp", sa.DateTime(), nullable=True, index=True),
        )

    if "workflow_runs" not in existing:
        op.create_table(
            "workflow_runs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("workflow_type", sa.String(100), nullable=False),
            sa.Column("state", sa.String(30), nullable=False),
            sa.Column("current_step", sa.String(100), nullable=True),
            sa.Column("context_json", sa.Text(), nullable=True),
            sa.Column("triggered_by", sa.String(100), nullable=False),
            sa.Column("parent_run_id", sa.Integer(), sa.ForeignKey("workflow_runs.id"), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.Column("scheduled_at", sa.DateTime(), nullable=True),
            sa.Column("timeout_at", sa.DateTime(), nullable=True),
            sa.Column("approval_deadline", sa.DateTime(), nullable=True),
            sa.Column("escalation_notified", sa.Boolean(), nullable=True),
            sa.CheckConstraint(
                "state IN ('PENDING','RUNNING','COMPLETED','FAILED','AWAITING_APPROVAL','CANCELLED','RETRY')",
                name="ck_workflow_runs_state",
            ),
        )

    if "task_runs" not in existing:
        op.create_table(
            "task_runs",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("workflow_run_id", sa.Integer(), sa.ForeignKey("workflow_runs.id"), nullable=False),
            sa.Column("task_name", sa.String(200), nullable=False),
            sa.Column("assignee_id", sa.String(100), nullable=False),
            sa.Column("state", sa.String(20), nullable=False),
            sa.Column("attempt_number", sa.Integer(), nullable=True),
            sa.Column("max_attempts", sa.Integer(), nullable=True),
            sa.Column("backoff_base", sa.Float(), nullable=True),
            sa.Column("scheduled_at", sa.DateTime(), nullable=True),
            sa.Column("worker_heartbeat", sa.DateTime(), nullable=True),
            sa.Column("worker_id", sa.String(100), nullable=True),
            sa.Column("started_at", sa.DateTime(), nullable=True),
            sa.Column("completed_at", sa.DateTime(), nullable=True),
            sa.Column("result_json", sa.Text(), nullable=True),
            sa.Column("error_text", sa.Text(), nullable=True),
            sa.Column("idempotency_key", sa.String(200), nullable=False, unique=True),
        )

    if "workflow_signals" not in existing:
        op.create_table(
            "workflow_signals",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("workflow_run_id", sa.Integer(), sa.ForeignKey("workflow_runs.id"), nullable=False),
            sa.Column("signal_type", sa.String(50), nullable=False),
            sa.Column("gate_id", sa.String(200), nullable=False, unique=True),
            sa.Column("payload_json", sa.Text(), nullable=True),
            sa.Column("created_by", sa.String(100), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("consumed_at", sa.DateTime(), nullable=True),
        )


def downgrade() -> None:
    """Drop all tables created by this migration (only if they exist)."""
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    existing = set(inspector.get_table_names())

    for table in [
        "workflow_signals", "task_runs", "workflow_runs", "agent_events",
        "messages", "directives", "learning_logs", "skills", "proposals",
        "projects", "agents", "departments",
    ]:
        if table in existing:
            op.drop_table(table)
