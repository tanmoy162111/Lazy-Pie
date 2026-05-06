import asyncio
import json
import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import sessionmaker

from api.deps import verify_api_key
from db.schema import Agent, AgentStatus, DirectiveRecord, TaskRun, db_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agents", tags=["agents"], dependencies=[Depends(verify_api_key)])


@router.get("/tree")
async def agents_tree(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        agents = session.query(Agent).all()
        # Collect all data inside session to avoid DetachedInstanceError
        agent_data = [
            {
                "id": a.id,
                "agent_id": a.agent_id,
                "name": a.name,
                "role": a.role,
                "status": a.status.value if a.status else "idle",
                "current_task_id": a.current_task_id,
                "manager_id": a.manager_id,
            }
            for a in agents
        ]
    if not agent_data:
        return None

    # Build tree from plain dicts
    by_id = {a["id"]: {**a, "children": []} for a in agent_data}
    root = None
    for a in agent_data:
        node = by_id[a["id"]]
        if a["manager_id"] and a["manager_id"] in by_id:
            by_id[a["manager_id"]]["children"].append(node)
        else:
            root = node
    return root


@router.get("/tasks")
async def tasks(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        busy = session.query(Agent).filter(Agent.status == AgentStatus.BUSY).all()
        result = []
        for a in busy:
            entry = {"agent_id": a.agent_id, "name": a.name, "current_task_id": a.current_task_id}
            if a.current_task_id:
                task = session.query(TaskRun).filter_by(id=a.current_task_id).first()
                if task:
                    entry["task_name"] = task.task_name
                    entry["task_status"] = task.state
            result.append(entry)
    return result


@router.get("/company/status")
async def company_status(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    today_start = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    with db_session(sf) as session:
        total = session.query(Agent).count()
        active = session.query(Agent).filter(Agent.status == AgentStatus.ACTIVE).count()
        directives_today = session.query(DirectiveRecord).filter(
            DirectiveRecord.created_at >= today_start
        ).count()
    return {"total_agents": total, "active_count": active, "directives_today": directives_today}


stream_router = APIRouter(prefix="/stream", tags=["stream"], dependencies=[Depends(verify_api_key)])


@stream_router.get("/agents")
async def stream_agents(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    last_statuses: dict[str, str] = {}  # per-request, not shared

    async def generate():
        nonlocal last_statuses
        while True:
            if await request.is_disconnected():
                break
            with db_session(sf) as session:
                agents = session.query(Agent).all()
                snapshot = {a.agent_id: a.status.value if a.status else "idle" for a in agents}
                payload = [
                    {"agent_id": a.agent_id, "status": a.status.value if a.status else "idle",
                     "current_task_id": a.current_task_id,
                     "last_active_at": a.last_active_at.isoformat() if a.last_active_at else None}
                    for a in agents
                ]
            if snapshot != last_statuses:
                last_statuses = snapshot
                yield f"data: {json.dumps(payload)}\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(generate(), media_type="text/event-stream")
