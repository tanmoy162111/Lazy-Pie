import asyncio
from datetime import datetime, UTC
from typing import Optional
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from db.schema import DirectiveRecord, db_session
from sqlalchemy.orm import sessionmaker

router = APIRouter(prefix="/directives", tags=["directives"])


class DirectiveCreate(BaseModel):
    content: str
    thread_id: str


class ApprovalRequest(BaseModel):
    approved: bool


@router.post("", status_code=201)
async def create_directive(body: DirectiveCreate, request: Request):
    sf: sessionmaker = request.app.state.session_factory
    queue: asyncio.Queue = request.app.state.directive_queue

    with db_session(sf) as session:
        record = DirectiveRecord(
            content=body.content,
            source="board",
            status="pending",
        )
        session.add(record)
        session.flush()
        directive_id = record.id

    await queue.put({"directive_id": directive_id, "thread_id": body.thread_id})

    return {"id": directive_id, "status": "pending", "thread_id": body.thread_id}


@router.get("")
async def list_directives(status: Optional[str] = None, request: Request = None):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        query = session.query(DirectiveRecord)
        if status:
            query = query.filter(DirectiveRecord.status == status)
        records = query.order_by(DirectiveRecord.created_at.desc()).limit(50).all()
    return [
        {"id": r.id, "content": r.content, "status": r.status,
         "created_at": r.created_at.isoformat() if r.created_at else None}
        for r in records
    ]


@router.post("/{directive_id}/approve")
async def approve_directive(directive_id: int, body: ApprovalRequest, request: Request):
    sf: sessionmaker = request.app.state.session_factory
    new_status = "approved" if body.approved else "cancelled"

    with db_session(sf) as session:
        record = session.query(DirectiveRecord).filter_by(id=directive_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="Directive not found")
        record.status = new_status
        record.completed_at = datetime.now(UTC)

    return {"id": directive_id, "status": new_status}
