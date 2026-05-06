# api/routers/tasks.py
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import sessionmaker

from api.deps import verify_api_key
from db.schema import TaskRun, db_session

router = APIRouter(prefix="/tasks", tags=["tasks"], dependencies=[Depends(verify_api_key)])


@router.get("")
async def list_tasks(request: Request, workflow_id: int | None = None, state: str | None = None):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        q = session.query(TaskRun)
        if workflow_id is not None:
            q = q.filter(TaskRun.workflow_run_id == workflow_id)
        if state:
            q = q.filter(TaskRun.state == state)
        rows = q.order_by(TaskRun.id).all()
        return [
            {
                "id": t.id,
                "workflow_run_id": t.workflow_run_id,
                "task_name": t.task_name,
                "assignee_id": t.assignee_id,
                "state": t.state,
                "attempt_number": t.attempt_number,
                "started_at": t.started_at.isoformat() if t.started_at else None,
                "completed_at": t.completed_at.isoformat() if t.completed_at else None,
            }
            for t in rows
        ]


@router.get("/{task_id}")
async def get_task(task_id: int, request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        t = session.query(TaskRun).filter_by(id=task_id).first()
        if t is None:
            raise HTTPException(status_code=404, detail="task not found")
        return {
            "id": t.id,
            "workflow_run_id": t.workflow_run_id,
            "task_name": t.task_name,
            "assignee_id": t.assignee_id,
            "state": t.state,
            "attempt_number": t.attempt_number,
            "error_text": t.error_text,
            "result_json": t.result_json,
        }
