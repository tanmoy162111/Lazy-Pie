# api/routers/workflows.py
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import sessionmaker

from api.deps import verify_api_key
from db.schema import AgentEvent, TaskRun, WorkflowRun, db_session

router = APIRouter(prefix="/workflows", tags=["workflows"], dependencies=[Depends(verify_api_key)])


class WorkflowCreate(BaseModel):
    directive: str
    workflow_type: str = "ceo_directive"


@router.post("", status_code=201)
async def create_workflow(body: WorkflowCreate, request: Request):
    orchestrator = request.app.state.orchestrator
    if orchestrator is None:
        raise HTTPException(status_code=503, detail="orchestrator not initialised")
    wf = await orchestrator.create_workflow(
        workflow_type=body.workflow_type,
        directive=body.directive,
        triggered_by="board",
    )
    return {
        "id": wf.id,
        "state": wf.state,
        "workflow_type": wf.workflow_type,
        "created_at": wf.created_at.isoformat() if wf.created_at else None,
    }


@router.get("")
async def list_workflows(request: Request, state: str | None = None):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        q = session.query(WorkflowRun)
        if state:
            q = q.filter(WorkflowRun.state == state)
        rows = q.order_by(WorkflowRun.created_at.desc()).limit(50).all()
        return [
            {
                "id": r.id,
                "workflow_type": r.workflow_type,
                "state": r.state,
                "current_step": r.current_step,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]


@router.get("/{workflow_id}")
async def get_workflow(workflow_id: int, request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        wf = session.query(WorkflowRun).filter_by(id=workflow_id).first()
        if wf is None:
            raise HTTPException(status_code=404, detail="workflow not found")
        tasks = session.query(TaskRun).filter_by(workflow_run_id=workflow_id).all()
        return {
            "id": wf.id,
            "workflow_type": wf.workflow_type,
            "state": wf.state,
            "current_step": wf.current_step,
            "triggered_by": wf.triggered_by,
            "created_at": wf.created_at.isoformat() if wf.created_at else None,
            "tasks": [
                {
                    "id": t.id,
                    "task_name": t.task_name,
                    "assignee_id": t.assignee_id,
                    "state": t.state,
                    "attempt_number": t.attempt_number,
                }
                for t in tasks
            ],
        }


@router.post("/{workflow_id}/cancel")
async def cancel_workflow(workflow_id: int, request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        wf = session.query(WorkflowRun).filter_by(id=workflow_id).first()
        if wf is None:
            raise HTTPException(status_code=404, detail="workflow not found")
        if wf.state in ("COMPLETED", "FAILED", "CANCELLED"):
            raise HTTPException(status_code=409, detail=f"workflow already in terminal state: {wf.state}")
        wf.state = "CANCELLED"
        session.add(AgentEvent(
            agent_id="board",
            event_type="workflow.cancelled",
            message=f"workflow {workflow_id} cancelled by user",
            event_metadata={"workflow_id": workflow_id},
        ))
    return {"id": workflow_id, "state": "CANCELLED"}
