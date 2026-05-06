import json
import logging

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from pydantic import BaseModel

from api.deps import verify_api_key

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"], dependencies=[Depends(verify_api_key)])


class CEOChatRequest(BaseModel):
    message: str
    thread_id: str


@router.post("/ceo")
async def chat_ceo(body: CEOChatRequest, request: Request):
    ceo = getattr(request.app.state, "ceo_agent", None)
    if ceo is None:
        return StreamingResponse(
            iter([b'data: {"error": "CEO agent not initialized"}\n\ndata: [DONE]\n\n']),
            media_type="text/event-stream",
        )

    graph = ceo.conversation_graph
    config = {"configurable": {"thread_id": body.thread_id}}

    async def generate():
        try:
            state = await graph.aget_state(config)
            if state.next:
                input_ = Command(resume=body.message)
            else:
                input_ = {
                    "messages": [HumanMessage(content=body.message)],
                    "turn_count": 0,
                    "directive_ready": False,
                }

            async for event in graph.astream_events(input_, config, version="v2"):
                if event["event"] == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk and hasattr(chunk, "content") and chunk.content:
                        yield f"data: {json.dumps({'token': chunk.content})}\n\n"

            final_state = await graph.aget_state(config)
            if final_state.next:
                for task in (final_state.tasks or []):
                    for intr in (getattr(task, "interrupts", None) or []):
                        yield f"data: {json.dumps({'question': str(intr.value)})}\n\n"

        except Exception as e:
            logger.error(f"CEO chat error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
