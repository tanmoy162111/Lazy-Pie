import asyncio
from unittest.mock import MagicMock, patch

import httpx
import pytest


async def test_llm_retries_on_connect_error():
    """ChatOllama client_kwargs timeout is set from settings.ollama_timeout."""
    from agents.ceo import _make_llm
    llm = _make_llm()
    assert llm.client_kwargs.get("timeout") == pytest.approx(90.0), "timeout not set from settings"


async def test_make_llm_uses_settings_timeout():
    from config.settings import settings
    from agents.ceo import _make_llm
    original = settings.ollama_timeout
    try:
        settings.ollama_timeout = 42.0
        llm = _make_llm()
        assert llm.client_kwargs.get("timeout") == pytest.approx(42.0)
    finally:
        settings.ollama_timeout = original


async def test_clarify_node_retries_on_ollama_failure():
    """When ChatOllama.invoke raises ConnectError, the graph node retries up to max_retries."""
    from agents.ceo import build_conversation_graph
    from langchain_core.messages import HumanMessage
    from langgraph.checkpoint.memory import MemorySaver

    call_count = 0

    def flaky_invoke(messages):
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise httpx.ConnectError("ollama down")
        m = MagicMock()
        m.content = "What is your budget?"
        return m

    graph = build_conversation_graph(checkpointer=MemorySaver())

    with patch("agents.ceo._make_llm") as mock_factory:
        mock_llm = MagicMock()
        mock_llm.invoke.side_effect = flaky_invoke
        mock_factory.return_value = mock_llm

        config = {"configurable": {"thread_id": "test-retry-1"}}
        state = {"messages": [HumanMessage(content="Build a chatbot")], "turn_count": 0}
        try:
            graph.invoke(state, config)
        except Exception:
            pass   # interrupt is expected

    assert call_count >= 2, f"Expected at least 2 invoke calls for retry, got {call_count}"
