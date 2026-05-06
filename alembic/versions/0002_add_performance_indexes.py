"""add performance indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-06

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: Union[str, Sequence[str], None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _index_exists(bind, index_name: str) -> bool:
    """Check whether a named index exists in the SQLite database."""
    result = bind.execute(
        sa.text("SELECT name FROM sqlite_master WHERE type='index' AND name=:name"),
        {"name": index_name},
    ).fetchone()
    return result is not None


def upgrade() -> None:
    """Add performance indexes to task_runs and workflow_runs."""
    bind = op.get_bind()

    if not _index_exists(bind, "ix_task_runs_state_heartbeat"):
        with op.batch_alter_table("task_runs", schema=None) as batch_op:
            batch_op.create_index(
                "ix_task_runs_state_heartbeat",
                ["state", "worker_heartbeat"],
                unique=False,
            )

    if not _index_exists(bind, "ix_task_runs_workflow_state"):
        with op.batch_alter_table("task_runs", schema=None) as batch_op:
            batch_op.create_index(
                "ix_task_runs_workflow_state",
                ["workflow_run_id", "state"],
                unique=False,
            )

    if not _index_exists(bind, "ix_workflow_runs_state"):
        with op.batch_alter_table("workflow_runs", schema=None) as batch_op:
            batch_op.create_index(
                "ix_workflow_runs_state",
                ["state"],
                unique=False,
            )


def downgrade() -> None:
    """Remove performance indexes."""
    bind = op.get_bind()

    if _index_exists(bind, "ix_workflow_runs_state"):
        with op.batch_alter_table("workflow_runs", schema=None) as batch_op:
            batch_op.drop_index("ix_workflow_runs_state")

    if _index_exists(bind, "ix_task_runs_workflow_state"):
        with op.batch_alter_table("task_runs", schema=None) as batch_op:
            batch_op.drop_index("ix_task_runs_workflow_state")

    if _index_exists(bind, "ix_task_runs_state_heartbeat"):
        with op.batch_alter_table("task_runs", schema=None) as batch_op:
            batch_op.drop_index("ix_task_runs_state_heartbeat")
