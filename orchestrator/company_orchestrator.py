# orchestrator/company_orchestrator.py
import asyncio
import json
import logging
import uuid
from datetime import UTC, datetime

import structlog
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker

from agents.base import BaseAgent, TaskResult
from db.schema import AgentEvent, TaskRun, WorkflowRun, db_session

logger = logging.getLogger(__name__)
log = structlog.get_logger()


class CompanyOrchestrator:
    def __init__(self, session_factory: sessionmaker, agent_registry: dict[str, BaseAgent]):
        self._session_factory = session_factory
        self._agents = agent_registry
        self._llm_semaphore = asyncio.Semaphore(2)

    async def create_workflow(
        self,
        workflow_type: str,
        directive: str,
        triggered_by: str = "board",
    ) -> WorkflowRun:
        with db_session(self._session_factory) as session:
            wf = WorkflowRun(
                workflow_type=workflow_type,
                state="PENDING",
                context_json=json.dumps({"directive": directive}),
                triggered_by=triggered_by,
            )
            session.add(wf)
            session.flush()
            session.add(AgentEvent(
                agent_id="orchestrator",
                event_type="workflow.created",
                message=f"workflow {wf.id} created: {workflow_type}",
                event_metadata={"workflow_id": wf.id, "directive": directive},
            ))
            session.flush()
            wf_id = wf.id

        with db_session(self._session_factory) as session:
            wf = session.query(WorkflowRun).filter_by(id=wf_id).first()
            session.refresh(wf)
            session.expunge(wf)
            return wf

    async def dispatch_next_task(self, workflow_run_id: int) -> TaskRun | None:
        worker_id = str(uuid.uuid4())
        with db_session(self._session_factory) as session:
            # SQLite-specific: UPDATE...WHERE id=(SELECT...LIMIT 1) RETURNING id — atomic claim
            row = session.execute(
                text(
                    "UPDATE task_runs SET state='RUNNING', worker_id=:wid, "
                    "started_at=:now, worker_heartbeat=:now "
                    "WHERE id=("
                    "  SELECT id FROM task_runs "
                    "  WHERE workflow_run_id=:wfid AND state='PENDING' "
                    "    AND (scheduled_at IS NULL OR scheduled_at <= :now) "
                    "  ORDER BY id LIMIT 1"
                    ") RETURNING id"
                ),
                {"wid": worker_id, "now": datetime.now(UTC), "wfid": workflow_run_id},
            ).fetchone()

            if row is None:
                return None

            task_id = row[0]
            structlog.contextvars.bind_contextvars(task_id=task_id, workflow_run_id=workflow_run_id)
            session.add(AgentEvent(
                agent_id="orchestrator",
                event_type="task.assigned",
                message=f"task {task_id} assigned to worker {worker_id}",
                event_metadata={"task_id": task_id, "workflow_run_id": workflow_run_id},
            ))
            session.flush()

        with db_session(self._session_factory) as session:
            task = session.query(TaskRun).filter_by(id=task_id).first()
            session.refresh(task)
            session.expunge(task)
            return task

    async def handle_result(self, task_run_id: int, result: TaskResult) -> None:
        with db_session(self._session_factory) as session:
            task = session.query(TaskRun).filter_by(id=task_run_id).first()
            if task is None:
                log.warning("handle_result: task not found", task_run_id=task_run_id)
                return

            if result.success:
                task.state = "COMPLETED"
                task.completed_at = datetime.now(UTC)
                if result.output:
                    task.result_json = json.dumps(result.output)
                event_type = "task.completed"

                wf = session.query(WorkflowRun).filter_by(id=task.workflow_run_id).first()
                if wf:
                    wf.current_step = task.task_name
                    wf.updated_at = datetime.now(UTC)
                    remaining = session.query(TaskRun).filter(
                        TaskRun.workflow_run_id == wf.id,
                        TaskRun.state.notin_(["COMPLETED", "FAILED"]),
                    ).count()
                    if remaining == 0 and wf.state not in ("AWAITING_APPROVAL", "FAILED", "CANCELLED"):
                        wf.state = "COMPLETED"
            else:
                task.attempt_number += 1
                if task.attempt_number < task.max_attempts:
                    task.state = "RETRY"
                    task.error_text = result.error
                    event_type = "task.retried"
                else:
                    task.state = "FAILED"
                    task.error_text = result.error
                    task.completed_at = datetime.now(UTC)
                    event_type = "task.failed"

                    wf = session.query(WorkflowRun).filter_by(id=task.workflow_run_id).first()
                    if wf:
                        wf.state = "FAILED"
                        wf.updated_at = datetime.now(UTC)

            session.add(AgentEvent(
                agent_id="orchestrator",
                event_type=event_type,
                message=f"task {task_run_id}: {event_type}",
                event_metadata={"task_id": task_run_id, "success": result.success},
            ))

    async def resume_incomplete_workflows(self) -> None:
        with db_session(self._session_factory) as session:
            incomplete = session.query(WorkflowRun).filter(
                WorkflowRun.state.in_(["RUNNING", "PENDING"])
            ).all()
            count = 0
            for wf in incomplete:
                pending = session.query(TaskRun).filter(
                    TaskRun.workflow_run_id == wf.id,
                    TaskRun.state.in_(["PENDING", "RETRY"]),
                ).count()
                count += pending
                # Reset orphaned RUNNING tasks to PENDING so they can be re-claimed
                session.query(TaskRun).filter(
                    TaskRun.workflow_run_id == wf.id,
                    TaskRun.state == "RUNNING",
                ).update({"state": "PENDING", "worker_id": None, "worker_heartbeat": None})
            workflow_count = len(incomplete)  # capture while inside session

        log.info("resume_incomplete_workflows", workflow_count=workflow_count, tasks_requeued=count)

    async def _call_llm(self, agent: BaseAgent, prompt: str) -> str:
        async with self._llm_semaphore:
            return await agent._execute_prompt(prompt)  # type: ignore[attr-defined]

    async def heartbeat_loop(self, task_run_id: int, interval: int = 15) -> None:
        while True:
            await asyncio.sleep(interval)
            with db_session(self._session_factory) as session:
                session.query(TaskRun).filter_by(id=task_run_id, state="RUNNING").update(
                    {"worker_heartbeat": datetime.now(UTC)}
                )

    async def reaper_loop(self, check_interval: int = 30, stale_threshold: int = 60) -> None:
        from datetime import timedelta
        while True:
            await asyncio.sleep(check_interval)
            cutoff_dt = datetime.now(UTC) - timedelta(seconds=stale_threshold)
            try:
                with db_session(self._session_factory) as session:
                    stale = session.query(TaskRun).filter(
                        TaskRun.state == "RUNNING",
                        TaskRun.worker_heartbeat < cutoff_dt,
                    ).all()
                    for task in stale:
                        task.state = "RETRY"
                        task.worker_id = None
                        task.worker_heartbeat = None
                        session.add(AgentEvent(
                            agent_id="orchestrator",
                            event_type="task.retried",
                            message=f"task {task.id} reaped (stale heartbeat)",
                            event_metadata={"task_id": task.id},
                        ))
                    if stale:
                        log.info("reaper_loop: reset stale tasks", count=len(stale))
            except Exception as e:
                log.warning("reaper_loop error", error=str(e))

    async def approval_watcher(self, check_interval: int = 300) -> None:
        while True:
            await asyncio.sleep(check_interval)
            try:
                with db_session(self._session_factory) as session:
                    now = datetime.now(UTC)
                    awaiting = session.query(WorkflowRun).filter(
                        WorkflowRun.state == "AWAITING_APPROVAL",
                        WorkflowRun.approval_deadline.isnot(None),
                    ).all()
                    for wf in awaiting:
                        if wf.approval_deadline and now > wf.approval_deadline:
                            if not wf.escalation_notified:
                                wf.escalation_notified = True
                                session.add(AgentEvent(
                                    agent_id="orchestrator",
                                    event_type="approval.escalated",
                                    message=f"workflow {wf.id} approval deadline passed",
                                    event_metadata={"workflow_id": wf.id},
                                ))
                            # Auto-cancel if 2x past deadline
                            delta = wf.approval_deadline - wf.created_at
                            double_deadline = wf.approval_deadline + delta
                            if now > double_deadline:
                                wf.state = "CANCELLED"
                                session.add(AgentEvent(
                                    agent_id="orchestrator",
                                    event_type="workflow.cancelled",
                                    message=f"workflow {wf.id} auto-cancelled (2x deadline)",
                                    event_metadata={"workflow_id": wf.id},
                                ))
            except Exception as e:
                log.warning("approval_watcher error", error=str(e))
