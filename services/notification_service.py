from enum import Enum
from typing import Optional
from datetime import datetime, UTC
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


class NotificationType(str, Enum):
    PROPOSAL = "proposal"
    PROJECT = "project"
    DIRECTIVE = "directive"
    STATUS = "status"
    APPROVAL = "approval"


class Notification(BaseModel):
    id: int
    notification_type: NotificationType
    title: str
    content: str
    priority: str = "normal"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    read_at: Optional[datetime] = None
    action_required: bool = False


class BoardNotificationService:
    def __init__(self, session_factory=None):
        self._notifications = []
        self._notification_count = 0
        self._session_factory = session_factory
    
    async def notify(
        self,
        notification_type: NotificationType,
        title: str,
        content: str,
        priority: str = "normal",
        action_required: bool = False
    ) -> Notification:
        self._notification_count += 1
        
        notification = Notification(
            id=self._notification_count,
            notification_type=notification_type,
            title=title,
            content=content,
            priority=priority,
            action_required=action_required
        )
        
        self._notifications.append(notification)
        
        logger.info(f"Board notification #{notification.id}: {title}")
        return notification
    
    async def notify_proposal_approval(self, proposal_id: int, project_title: str, summary: str) -> Notification:
        return await self.notify(
            notification_type=NotificationType.PROPOSAL,
            title=f"Proposal Approval Needed #{proposal_id}",
            content=f"Project: {project_title}\n\n{summary}",
            priority="high",
            action_required=True
        )
    
    async def notify_directive(self, directive: str) -> Notification:
        return await self.notify(
            notification_type=NotificationType.DIRECTIVE,
            title="New Board Directive",
            content=directive,
            priority="high"
        )
    
    async def notify_project_discovered(self, project_title: str, budget: str) -> Notification:
        return await self.notify(
            notification_type=NotificationType.PROJECT,
            title=f"New Project Discovered: {project_title}",
            content=f"Budget: {budget}",
            priority="normal"
        )
    
    async def mark_as_read(self, notification_id: int) -> Optional[Notification]:
        for notification in self._notifications:
            if notification.id == notification_id:
                notification.read_at = datetime.now(UTC)
                return notification
        return None
    
    async def request_approval(
        self,
        workflow_run_id: int,
        gate_id: str,
        payload: dict | None = None,
    ) -> dict:
        if self._session_factory is None:
            raise RuntimeError("request_approval requires a session_factory")

        from db.schema import WorkflowSignal, db_session
        import json

        with db_session(self._session_factory) as session:
            sig = WorkflowSignal(
                workflow_run_id=workflow_run_id,
                signal_type="approval",
                gate_id=gate_id,
                payload_json=json.dumps(payload or {}),
                created_by="system",
            )
            session.add(sig)

        await self.notify(
            notification_type=NotificationType.APPROVAL,
            title="Approval Required",
            content=f"Gate: {gate_id}",
            priority="high",
            action_required=True,
        )

        return {"gate_id": gate_id, "workflow_run_id": workflow_run_id}

    async def approve_item(self, gate_id: str, approved: bool = True) -> dict:
        from db.schema import WorkflowSignal, WorkflowRun, AgentEvent, db_session

        if self._session_factory is None:
            raise RuntimeError("approve_item requires a session_factory")

        with db_session(self._session_factory) as session:
            sig = session.query(WorkflowSignal).filter_by(gate_id=gate_id).first()
            if sig is None:
                return {"error": "gate not found", "gate_id": gate_id}

            now = datetime.now(UTC)
            sig.consumed_at = now

            wf = session.query(WorkflowRun).filter_by(id=sig.workflow_run_id).first()
            if wf:
                wf.state = "RUNNING" if approved else "CANCELLED"
                wf.updated_at = now

            event_type = "approval.granted" if approved else "approval.rejected"
            session.add(AgentEvent(
                agent_id="board",
                event_type=event_type,
                message=f"approval {gate_id}: {'granted' if approved else 'rejected'}",
                event_metadata={"gate_id": gate_id},
            ))

        return {"gate_id": gate_id, "consumed_at": now.isoformat()}

    def get_pending_approvals(self) -> list[dict]:
        if self._session_factory is None:
            return []
        from db.schema import WorkflowSignal, db_session
        import json
        with db_session(self._session_factory) as session:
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
    
    def get_unread_notifications(self) -> list[Notification]:
        return [n for n in self._notifications if n.read_at is None]
    
    def get_all_notifications(self) -> list[Notification]:
        return self._notifications.copy()
    
    def get_action_required(self) -> list[Notification]:
        return [n for n in self._notifications if n.action_required and n.read_at is None]


async def create_notification_service(session_factory=None) -> BoardNotificationService:
    return BoardNotificationService(session_factory=session_factory)


if __name__ == "__main__":
    import asyncio

    async def main():
        service = await create_notification_service()

        # request_approval now requires a session_factory and DB-backed workflow_run_id
        print("BoardNotificationService loaded — use with a session_factory for approvals.")

    asyncio.run(main())