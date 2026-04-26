# workflows/freelance_opportunity_pipeline.py
import hashlib
import json
import os
from datetime import datetime, timedelta, UTC
from pathlib import Path

from orchestrator.company_orchestrator import CompanyOrchestrator
from agents.base import Task, TaskResult
from db.schema import WorkflowRun, TaskRun, WorkflowSignal, AgentEvent, db_session

MOCK_PROJECTS = [
    {"title": "Build React Dashboard", "description": "react typescript frontend dashboard", "budget": "$1500"},
    {"title": "FastAPI Backend Service", "description": "python fastapi rest api backend", "budget": "$2000"},
    {"title": "Write marketing copy", "description": "content writing blog posts", "budget": "$300"},
]


def _ikey(workflow_id: int, step: str) -> str:
    return hashlib.sha256(f"{workflow_id}:{step}:0".encode()).hexdigest()[:32]


class FreelanceOpportunityPipeline:
    STEPS = ["discover_projects", "score_fit", "draft_proposal", "await_approval", "export_proposal"]

    def __init__(self, orchestrator: CompanyOrchestrator, output_dir: str = "output/proposals"):
        self._orchestrator = orchestrator
        self._sf = orchestrator._session_factory
        self._output_dir = Path(output_dir)

    async def run(self, directive: str) -> WorkflowRun:
        wf = await self._orchestrator.create_workflow(
            workflow_type="freelance_opportunity",
            directive=directive,
            triggered_by="board",
        )

        with db_session(self._sf) as session:
            for step in self.STEPS:
                session.add(TaskRun(
                    workflow_run_id=wf.id,
                    task_name=step,
                    assignee_id=self._assignee(step),
                    state="PENDING",
                    idempotency_key=_ikey(wf.id, step),
                ))
            session.query(WorkflowRun).filter_by(id=wf.id).update({"state": "RUNNING"})

        # Execute steps up to (and including) await_approval
        context = json.loads(wf.context_json or "{}")
        context["directive"] = directive

        # Step 1: discover
        context["projects"] = MOCK_PROJECTS
        # Step 2: score
        analyst = self._orchestrator._agents.get("analyst")
        if analyst:
            context["scored_projects"] = analyst.score_projects(context["projects"])
        else:
            context["scored_projects"] = context["projects"]

        # Step 3: draft
        top = context["scored_projects"][0] if context["scored_projects"] else {}
        context["draft"] = (
            f"# Proposal: {top.get('title', 'Project')}\n\n"
            f"Budget estimate: {top.get('budget', 'TBD')}\n\n"
            f"We propose to deliver this project using our proven tech stack.\n"
        )

        # Step 4: pause for approval
        approval_deadline = datetime.now(UTC) + timedelta(hours=24)
        gate_id = f"freelance_{wf.id}_approval"

        with db_session(self._sf) as session:
            wf_row = session.query(WorkflowRun).filter_by(id=wf.id).first()
            wf_row.state = "AWAITING_APPROVAL"
            wf_row.current_step = "await_approval"
            wf_row.approval_deadline = approval_deadline
            wf_row.context_json = json.dumps(context)

            # Mark steps 1-3 as completed
            for step in ["discover_projects", "score_fit", "draft_proposal"]:
                session.query(TaskRun).filter_by(
                    workflow_run_id=wf.id, task_name=step
                ).update({"state": "COMPLETED"})

            session.add(WorkflowSignal(
                workflow_run_id=wf.id,
                signal_type="approval",
                gate_id=gate_id,
                payload_json=json.dumps({"title": top.get("title", ""), "draft_preview": context["draft"][:200]}),
                created_by="system",
            ))
            session.add(AgentEvent(
                agent_id="orchestrator",
                event_type="approval.requested",
                message=f"workflow {wf.id} awaiting proposal approval",
                event_metadata={"workflow_id": wf.id, "gate_id": gate_id},
            ))
            session.flush()
            wf_id = wf.id

        with db_session(self._sf) as session:
            result = session.query(WorkflowRun).filter_by(id=wf_id).first()
            session.refresh(result)
            session.expunge(result)
            return result

    async def resume_after_approval(self, workflow_run_id: int) -> WorkflowRun:
        with db_session(self._sf) as session:
            wf = session.query(WorkflowRun).filter_by(id=workflow_run_id).first()
            if wf is None or wf.state not in ("RUNNING", "AWAITING_APPROVAL"):
                return wf

            context = json.loads(wf.context_json or "{}")
            draft = context.get("draft", "# Proposal\n\nNo draft available.")

            self._output_dir.mkdir(parents=True, exist_ok=True)
            output_file = self._output_dir / f"{workflow_run_id}.md"
            output_file.write_text(draft)

            for step in ["await_approval", "export_proposal"]:
                session.query(TaskRun).filter_by(
                    workflow_run_id=workflow_run_id, task_name=step
                ).update({"state": "COMPLETED"})

            session.query(WorkflowRun).filter_by(id=workflow_run_id).update({
                "state": "COMPLETED",
                "current_step": "export_proposal",
            })

            session.add(AgentEvent(
                agent_id="orchestrator",
                event_type="workflow.completed",
                message=f"workflow {workflow_run_id} completed, proposal exported",
                event_metadata={"workflow_id": workflow_run_id, "output": str(output_file)},
            ))

        with db_session(self._sf) as session:
            result = session.query(WorkflowRun).filter_by(id=workflow_run_id).first()
            session.refresh(result)
            session.expunge(result)
            return result

    def _assignee(self, step: str) -> str:
        return {
            "discover_projects": "researcher",
            "score_fit": "analyst",
            "draft_proposal": "proposal_writer",
            "await_approval": "board",
            "export_proposal": "system",
        }.get(step, "system")
