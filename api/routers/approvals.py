# api/routers/approvals.py
import json
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import sessionmaker

from api.deps import verify_api_key
from db.schema import AgentEvent, WorkflowRun, WorkflowSignal, db_session

router = APIRouter(prefix="/approvals", tags=["approvals"], dependencies=[Depends(verify_api_key)])


@router.get("/pending")
async def pending_approvals(request: Request):
    sf: sessionmaker = request.app.state.session_factory
    with db_session(sf) as session:
        sigs = session.query(WorkflowSignal).filter(
            WorkflowSignal.signal_type == "approval",
            WorkflowSignal.consumed_at.is_(None),
        ).all()
        return [
            {
                "gate_id": s.gate_id,
                "workflow_run_id": s.workflow_run_id,
                "payload": json.loads(s.payload_json or "{}"),
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sigs
        ]


def _consume_gate(sf, gate_id: str, approved: bool) -> dict:
    with db_session(sf) as session:
        sig = session.query(WorkflowSignal).filter_by(gate_id=gate_id).first()
        if sig is None:
            raise HTTPException(status_code=404, detail="gate not found")
        if sig.consumed_at is not None:
            raise HTTPException(status_code=409, detail="gate already consumed")

        now = datetime.now(UTC)
        sig.consumed_at = now

        wf = session.query(WorkflowRun).filter_by(id=sig.workflow_run_id).first()
        new_state = "RUNNING" if approved else "CANCELLED"
        if wf:
            wf.state = new_state
            wf.updated_at = now

        event_type = "approval.granted" if approved else "approval.rejected"
        session.add(AgentEvent(
            agent_id="board",
            event_type=event_type,
            message=f"gate {gate_id} {event_type}",
            event_metadata={"gate_id": gate_id, "workflow_run_id": sig.workflow_run_id},
        ))

    return {"gate_id": gate_id, "consumed_at": now.isoformat(), "workflow_state": new_state}


@router.post("/{gate_id}/approve")
async def approve_gate(gate_id: str, request: Request):
    return _consume_gate(request.app.state.session_factory, gate_id, approved=True)


@router.post("/{gate_id}/reject")
async def reject_gate(gate_id: str, request: Request):
    return _consume_gate(request.app.state.session_factory, gate_id, approved=False)
