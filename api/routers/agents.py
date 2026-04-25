import asyncio
import json
import logging
from datetime import datetime, UTC
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from db.schema import Agent, AgentStatus, DirectiveRecord, db_session
from sqlalchemy.orm import sessionmaker

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/agents", tags=["agents"])

_last_statuses: dict[str, str] = {}


def _build_tree(agents: list) -> dict | None:
    by_id = {a.id: {"agent_id": a.agent_id, "name": a.name, "role": a.role,
                     "status": a.status.value if a.status else "idle",
                     "current_task_id": a.current_task_id, "children": []}
             for a in agents}
    root = None
    for a in agents:
        node = by_id[a.id]
        if a.manager_id and a.manager_id in by_id:
            by_id[a.manager_id]["children"].append(node)
        else:
            root = node
    return root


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
                rec = session.query(DirectiveRecord).filter_by(id=a.current_task_id).first()
                if rec:
                    entry["task_content"] = rec.content
                    entry["task_status"] = rec.status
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


stream_router = APIRouter(prefix="/stream", tags=["stream"])


@stream_router.get("/agents")
async def stream_agents(request: Request):
    sf: sessionmaker = request.app.state.session_factory

    async def generate():
        while True:
            if await request.is_disconnected():
                break
            with db_session(sf) as session:
                agents = session.query(Agent).all()
                snapshot = {a.agent_id: a.status.value if a.status else "idle" for a in agents}
                payload = [
                    {
                        "agent_id": a.agent_id,
                        "status": a.status.value if a.status else "idle",
                        "current_task_id": a.current_task_id,
                        "last_active_at": a.last_active_at.isoformat() if a.last_active_at else None,
                    }
                    for a in agents
                ]
            changed = snapshot != _last_statuses
            if changed:
                _last_statuses.update(snapshot)
                yield f"data: {json.dumps(payload)}\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(generate(), media_type="text/event-stream")
