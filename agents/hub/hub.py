"""
Agent Communication Hub
Routes messages between agents, maintains message history, and coordinates communication.
"""

import json
import logging
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from collections import defaultdict
from dataclasses import dataclass, field
import uuid

from ..types.messages import (
    AgentMessage, MessageType, Priority, 
    TaskRequest, TaskResponse, AgentInfo
)
from ..registry.registry import agent_registry, AgentStatus
from ..skills.store import skill_store

logger = logging.getLogger(__name__)


@dataclass
class PendingMessage:
    """A message waiting for response."""
    message: AgentMessage
    future: asyncio.Future
    timeout: datetime
    retries: int = 0


class CommunicationHub:
    """
    Central hub for agent-to-agent communication.
    Handles message routing, queuing, and delivery.
    """

    def __init__(self, base_path: str = "./agents/hub"):
        self.base_path = Path(base_path)
        self.messages_dir = self.base_path / "messages"
        self.outbox_dir = self.base_path / "outbox"
        self.handlers: Dict[MessageType, List[Callable]] = defaultdict(list)
        self.pending_messages: Dict[str, PendingMessage] = {}
        self.message_history: List[AgentMessage] = []
        self.subscriptions: Dict[str, List[str]] = defaultdict(list)  # agent_id -> topics
        self._running = False
        self._ensure_dirs()

    def _ensure_dirs(self):
        """Create necessary directories."""
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.messages_dir.mkdir(exist_ok=True)
        self.outbox_dir.mkdir(exist_ok=True)

    def subscribe(self, agent_id: str, topic: str):
        """Subscribe agent to a topic."""
        self.subscriptions[agent_id].append(topic)
        logger.info(f"Agent {agent_id} subscribed to {topic}")

    def unsubscribe(self, agent_id: str, topic: str):
        """Unsubscribe agent from a topic."""
        if agent_id in self.subscriptions:
            self.subscriptions[agent_id].remove(topic)

    def register_handler(self, message_type: MessageType, handler: Callable):
        """Register a message handler."""
        self.handlers[message_type].append(handler)
        logger.info(f"Registered handler for {message_type}")

    async def send_message(
        self,
        sender: str,
        message_type: MessageType,
        content: Dict[str, Any],
        recipient: Optional[str] = None,
        priority: Priority = Priority.NORMAL,
        correlation_id: Optional[str] = None,
        wait_for_response: bool = False,
        timeout: int = 300,
    ) -> Optional[Dict[str, Any]]:
        """Send a message to an agent or broadcast."""
        message = AgentMessage(
            type=message_type,
            sender=sender,
            recipient=recipient,
            content=content,
            priority=priority,
            correlation_id=correlation_id,
        )

        # Store in history
        self.message_history.append(message)
        self._save_message(message)

        logger.info(f"Hub: {sender} -> {recipient or 'BROADCAST'} [{message_type.value}]")

        # Handle based on message type
        if recipient:
            await self._route_to_agent(message)
        else:
            await self._broadcast(message)

        # Wait for response if requested
        if wait_for_response and recipient:
            return await self._wait_for_response(message.id, timeout)

        return {"status": "sent", "message_id": message.id}

    def send_message_sync(
        self,
        sender: str,
        message_type: MessageType,
        content: Dict[str, Any],
        recipient: Optional[str] = None,
        priority: Priority = Priority.NORMAL,
    ) -> Dict[str, Any]:
        """Synchronous version of send_message."""
        message = AgentMessage(
            type=message_type,
            sender=sender,
            recipient=recipient,
            content=content,
            priority=priority,
        )

        self.message_history.append(message)
        self._save_message(message)

        # Route synchronously
        if recipient:
            agent = agent_registry.get_agent(recipient)
            if agent:
                asyncio.create_task(self._deliver_to_agent(message, agent))
        else:
            asyncio.create_task(self._broadcast(message))

        return {"status": "sent", "message_id": message.id}

    async def _route_to_agent(self, message: AgentMessage):
        """Route message to specific agent."""
        if not message.recipient:
            return

        agent = agent_registry.get_agent(message.recipient)
        if not agent:
            logger.warning(f"Message to unknown agent: {message.recipient}")
            return

        await self._deliver_to_agent(message, agent)

    async def _deliver_to_agent(self, message: AgentMessage, agent):
        """Deliver message to agent."""
        # Check if agent is available
        if agent.status != AgentStatus.IDLE:
            logger.warning(f"Agent {agent.name} not idle (status: {agent.status})")
            # Queue message for later delivery
            await self._queue_message(message, agent.id)
            return

        # Trigger handlers
        if message.type in self.handlers:
            for handler in self.handlers[message.type]:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(message)
                    else:
                        handler(message)
                except Exception as e:
                    logger.error(f"Handler error: {e}")

    async def _broadcast(self, message: AgentMessage):
        """Broadcast message to all subscribed agents."""
        # Handle broadcast-specific message types
        if message.type == MessageType.BROADCAST:
            content = message.content
            topic = content.get("topic", "general")

            for agent_id, topics in self.subscriptions.items():
                if topic in topics or "general" in topics:
                    agent = agent_registry.get_agent(agent_id)
                    if agent and agent.status == AgentStatus.IDLE:
                        await self._deliver_to_agent(message, agent)

        elif message.type == MessageType.HEARTBEAT:
            # Broadcast heartbeat - all agents respond
            pass

    async def _queue_message(self, message: AgentMessage, agent_id: str):
        """Queue message for later delivery."""
        queue_file = self.outbox_dir / f"{agent_id}_{message.id}.json"
        queue_file.write_text(json.dumps({
            "message": message.model_dump(),
            "queued_at": datetime.utcnow().isoformat(),
        }))

    async def _wait_for_response(
        self,
        correlation_id: str,
        timeout: int
    ) -> Optional[Dict[str, Any]]:
        """Wait for a response message."""
        future = asyncio.Future()
        expires = datetime.utcnow() + timedelta(seconds=timeout)

        pending = PendingMessage(
            message=AgentMessage(id=correlation_id, type=MessageType.QUERY, sender="", content={}),
            future=future,
            timeout=expires,
        )
        self.pending_messages[correlation_id] = pending

        try:
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
        except asyncio.TimeoutError:
            logger.warning(f"Timeout waiting for response to {correlation_id}")
            return None
        finally:
            self.pending_messages.pop(correlation_id, None)

    def handle_response(self, original_id: str, response: Dict[str, Any]):
        """Handle a response to a pending message."""
        if original_id in self.pending_messages:
            pending = self.pending_messages[original_id]
            pending.future.set_result(response)

    def _save_message(self, message: AgentMessage):
        """Save message to disk."""
        msg_file = self.messages_dir / f"{message.id}.json"
        msg_file.write_text(json.dumps(message.model_dump(), default=str, indent=2))

        # Keep only last 1000 messages in memory
        if len(self.message_history) > 1000:
            self.message_history = self.message_history[-1000:]

    def get_message_history(
        self,
        agent_id: Optional[str] = None,
        message_type: Optional[MessageType] = None,
        limit: int = 100
    ) -> List[AgentMessage]:
        """Get message history with optional filters."""
        messages = self.message_history

        if agent_id:
            messages = [
                m for m in messages
                if m.sender == agent_id or m.recipient == agent_id
            ]

        if message_type:
            messages = [m for m in messages if m.type == message_type]

        return messages[-limit:]

    def get_pending_count(self) -> int:
        """Get count of pending messages in outbox."""
        return len(list(self.outbox_dir.glob("*.json")))

    def get_statistics(self) -> Dict[str, Any]:
        """Get hub statistics."""
        return {
            "total_messages": len(self.message_history),
            "pending_messages": len(self.pending_messages),
            "queued_messages": self.get_pending_count(),
            "subscribed_agents": len(self.subscriptions),
            "registered_handlers": {str(k): len(v) for k, v in self.handlers.items()},
        }


# Global hub instance
hub = CommunicationHub()


# Built-in handlers
async def handle_task_request(message: AgentMessage):
    """Handle task request messages."""
    content = message.content
    task_type = content.get("task_type")

    # Get suggested skills
    suggested_skills = skill_store.suggest_skill(task_type, content)

    # Find available agents with matching capabilities
    available_agents = []
    for agent in agent_registry.get_idle_agents():
        for skill_id in agent.skills:
            if any(s.id == skill_id for s in suggested_skills):
                available_agents.append(agent)
                break

    if available_agents:
        # Route to best available agent
        best_agent = max(available_agents, key=lambda a: a.performance_score)
        response = await hub.send_message(
            sender="hub",
            message_type=MessageType.TASK_REQUEST,
            content=content,
            recipient=best_agent.id,
        )
        hub.handle_response(message.id, response)
    else:
        logger.warning(f"No available agents for task: {task_type}")


async def handle_heartbeat(message: AgentMessage):
    """Handle heartbeat messages."""
    agent_registry.heartbeat(message.sender)


# Register built-in handlers
hub.register_handler(MessageType.TASK_REQUEST, handle_task_request)
hub.register_handler(MessageType.HEARTBEAT, handle_heartbeat)