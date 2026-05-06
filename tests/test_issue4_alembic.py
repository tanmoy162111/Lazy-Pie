import os
import tempfile

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text


def alembic_cfg(db_path: str) -> Config:
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
    return cfg


@pytest.fixture
def tmp_db(tmp_path):
    return str(tmp_path / "test_lazy_pie.db")


def test_upgrade_creates_all_required_tables(tmp_db):
    command.upgrade(alembic_cfg(tmp_db), "head")
    engine = create_engine(f"sqlite:///{tmp_db}")
    tables = inspect(engine).get_table_names()
    for expected in ["workflow_runs", "task_runs", "agent_events", "workflow_signals",
                     "departments", "agents", "directives"]:
        assert expected in tables, f"missing table: {expected}"
    engine.dispose()


def test_downgrade_is_reversible(tmp_db):
    cfg = alembic_cfg(tmp_db)
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "-1")   # should not raise


def test_existing_data_survives_upgrade(tmp_db):
    from db.schema import WorkflowRun, db_session, init_db
    from sqlalchemy.orm import sessionmaker

    # Create schema without Alembic first (simulates existing install)
    engine = create_engine(f"sqlite:///{tmp_db}")
    init_db(engine)
    sf = sessionmaker(bind=engine)
    with db_session(sf) as s:
        s.add(WorkflowRun(workflow_type="test", state="COMPLETED", triggered_by="test"))
    engine.dispose()

    # Now run migrations — must not destroy data
    command.upgrade(alembic_cfg(tmp_db), "head")
    engine2 = create_engine(f"sqlite:///{tmp_db}")
    sf2 = sessionmaker(bind=engine2)
    with db_session(sf2) as s:
        count = s.query(WorkflowRun).count()
    assert count == 1
    engine2.dispose()


def test_reaper_query_uses_index(tmp_db):
    command.upgrade(alembic_cfg(tmp_db), "head")
    engine = create_engine(f"sqlite:///{tmp_db}")
    with engine.connect() as conn:
        rows = conn.execute(text(
            "EXPLAIN QUERY PLAN SELECT id FROM task_runs "
            "WHERE state='RUNNING' AND worker_heartbeat < '2026-01-01'"
        )).fetchall()
    plan = " ".join(str(r) for r in rows).lower()
    assert "ix_task_runs_state_heartbeat" in plan or "using index" in plan
    engine.dispose()


def test_dispatch_query_uses_index(tmp_db):
    command.upgrade(alembic_cfg(tmp_db), "head")
    engine = create_engine(f"sqlite:///{tmp_db}")
    with engine.connect() as conn:
        rows = conn.execute(text(
            "EXPLAIN QUERY PLAN SELECT id FROM task_runs "
            "WHERE workflow_run_id=1 AND state='PENDING'"
        )).fetchall()
    plan = " ".join(str(r) for r in rows).lower()
    assert "ix_task_runs_workflow_state" in plan or "using index" in plan
    engine.dispose()
