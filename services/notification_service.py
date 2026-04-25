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
        self._pending_approvals = []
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
        item_type: str,
        item_id: int,
        title: str,
        summary: str
    ) -> dict:
        approval_request = {
            "id": item_id,
            "type": item_type,
            "title": title,
            "summary": summary,
            "status": "pending",
            "requested_at": datetime.now(UTC).isoformat()
        }

        if self._session_factory:
            from db.schema import db_session, DirectiveRecord
            with db_session(self._session_factory) as session:
                record = DirectiveRecord(
                    content=f"{title}\n\n{summary}",
                    source=item_type,
                    status="pending",
                )
                session.add(record)
                session.flush()
                approval_request["directive_id"] = record.id

        self._pending_approvals.append(approval_request)

        await self.notify(
            notification_type=NotificationType.APPROVAL,
            title=f"{item_type.title()} Approval Needed",
            content=f"{title}\n\n{summary}",
            priority="high",
            action_required=True
        )

        return approval_request

    async def approve(self, item_id: int, approved: bool = True) -> dict:
        for approval in self._pending_approvals:
            if approval["id"] == item_id:
                approval["status"] = "approved" if approved else "rejected"
                approval["processed_at"] = datetime.now(UTC).isoformat()

                if self._session_factory and "directive_id" in approval:
                    from db.schema import db_session, DirectiveRecord
                    with db_session(self._session_factory) as session:
                        record = session.get(DirectiveRecord, approval["directive_id"])
                        if record:
                            record.status = approval["status"]
                            record.completed_at = datetime.now(UTC)

                return approval

        return {"error": "Item not found", "item_id": item_id}
    
    def get_pending_approvals(self) -> list[dict]:
        return [a for a in self._pending_approvals if a["status"] == "pending"]
    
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
        
        request = await service.request_approval(
            item_type="proposal",
            item_id=1,
            title="Build React Website",
            summary="Budget: $2000, Timeline: 2 weeks"
        )
        
        print(f"Approval request: {request}")
        
        result = await service.approve(1, approved=True)
        print(f"Approval result: {result}")
    
    asyncio.run(main())