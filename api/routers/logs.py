import asyncio
import hmac
import json
import logging

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import sessionmaker

import config.settings as _settings_module
from db.schema import AgentEvent, db_session

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/stream", tags=["stream"])

KEEPALIVE_INTERVAL = 15  # seconds
POLL_INTERVAL = 0.5       # seconds


@router.get("/logs")
async def stream_logs(
    request: Request,
    api_key: str | None = Query(None),   # SSE fallback
):
    # Auth: accept X-API-Key header OR ?api_key= query param (SSE fallback)
    secret = _settings_module.settings.api_secret_key
    if secret:
        header_key = request.headers.get("X-API-Key")
        effective_key = header_key or api_key
        if not hmac.compare_digest(effective_key or "", secret):
            raise HTTPException(status_code=403, detail="Invalid API key")

    sf: sessionmaker = request.app.state.session_factory
    last_id_header = request.headers.get("last-event-id", "0")
    try:
        last_seen_id = int(last_id_header)
    except ValueError:
        last_seen_id = 0

    async def generate():
        nonlocal last_seen_id
        idle_seconds = 0.0

        while True:
            if await request.is_disconnected():
                break

            with db_session(sf) as session:
                events = (
                    session.query(AgentEvent)
                    .filter(AgentEvent.id > last_seen_id)
                    .order_by(AgentEvent.id)
                    .limit(50)
                    .all()
                )
                # Collect all data inside session scope
                events_data = [
                    {
                        "id": ev.id,
                        "agent_id": ev.agent_id,
                        "event_type": ev.event_type,
                        "message": ev.message,
                        "timestamp": ev.timestamp.isoformat() if ev.timestamp else None,
                    }
                    for ev in events
                ]

            if events_data:
                for payload in events_data:
                    last_seen_id = payload["id"]
                    yield f"id: {payload['id']}\ndata: {json.dumps(payload)}\n\n"
                idle_seconds = 0.0
            else:
                idle_seconds += POLL_INTERVAL
                if idle_seconds >= KEEPALIVE_INTERVAL:
                    yield ": keep-alive\n\n"
                    idle_seconds = 0.0

            await asyncio.sleep(POLL_INTERVAL)

    return StreamingResponse(generate(), media_type="text/event-stream")
