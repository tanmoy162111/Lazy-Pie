"""
OpenCode Chat Integration
Receives messages from opencode and orchestrates the pipeline.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, List
import uuid
from datetime import datetime

router = APIRouter()


class ChatMessage(BaseModel):
    role: str = "user"
    content: str


class ChatRequest(BaseModel):
    message: str
    context: Optional[dict] = None


class ChatResponse(BaseModel):
    response: str
    action: Optional[str] = None
    project_slug: Optional[str] = None


PROJECT_KEYWORDS = {
    "create": ["create", "build", "make", "new project"],
    "status": ["status", "progress", "how is", "check"],
    "approve": ["approve", "yes", "confirm", "go ahead"],
    "reject": ["no", "reject", "not now", "skip"],
}


def parse_intent(message: str) -> dict:
    """Parse user message to determine intent."""
    message_lower = message.lower()

    for action, keywords in PROJECT_KEYWORDS.items():
        if any(kw in message_lower for kw in keywords):
            return {"intent": action, "message": message}

    return {"intent": "general", "message": message}


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Handle chat messages from opencode."""
    intent_data = parse_intent(request.message)

    if intent_data["intent"] == "create":
        return ChatResponse(
            response="I'd love to help you build something new! To get started, please tell me:\n\n1. What do you want to build?\n2. What problem does it solve?\n3. Any specific features or requirements?",
            action="collect_brief",
        )

    elif intent_data["intent"] == "status":
        return ChatResponse(
            response="Let me check the status of your projects...",
            action="check_status",
        )

    elif intent_data["intent"] == "approve":
        return ChatResponse(
            response="Which checkpoint would you like to approve? (brief/deploy/marketing)",
            action="clarify_approval",
        )

    elif intent_data["intent"] == "reject":
        return ChatResponse(
            response="Which checkpoint would you like to reject? (brief/deploy/marketing)",
            action="clarify_rejection",
        )

    else:
        return ChatResponse(
            response=f"I understand you said: '{request.message}'. How can I help you today?\n\nYou can:\n- Tell me about a new project you'd like to build\n- Ask about the status of existing projects\n- Approve or reject checkpoints",
            action="help",
        )


@router.post("/webhook/approval")
async def webhook_approval(slug: str, checkpoint: str, approved: bool, reason: str = None):
    """Webhook for external approval triggers."""
    from .checkpoints import router as checkpoints_router

    return {
        "status": "received",
        "slug": slug,
        "checkpoint": checkpoint,
        "approved": approved,
    }


@router.get("/status")
async def get_system_status():
    """Get overall system status for the chat interface."""
    from ..services.watchdog import watchdog

    watchdog_status = watchdog.get_status()

    return {
        "status": "ready",
        "watchdog": watchdog_status,
        "queue": "paused" if watchdog_status.get("is_paused") else "running",
    }
