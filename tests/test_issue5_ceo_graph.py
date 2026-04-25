import pytest
from agents.ceo import build_conversation_graph, ConversationState, should_clarify_router


class TestShouldClarifyRouter:
    def test_clarify_when_under_5_turns(self):
        state: ConversationState = {
            "messages": [],
            "turn_count": 0,
            "directive_ready": False,
        }
        assert should_clarify_router(state) == "clarify"

    def test_distribute_at_5_turns(self):
        state: ConversationState = {
            "messages": [],
            "turn_count": 5,
            "directive_ready": False,
        }
        assert should_clarify_router(state) == "distribute"

    def test_distribute_when_directive_ready(self):
        state: ConversationState = {
            "messages": [],
            "turn_count": 2,
            "directive_ready": True,
        }
        assert should_clarify_router(state) == "distribute"


class TestBuildConversationGraph:
    def test_graph_compiles_without_error(self):
        from langgraph.checkpoint.memory import MemorySaver
        graph = build_conversation_graph(checkpointer=MemorySaver())
        assert graph is not None

    def test_graph_has_required_nodes(self):
        from langgraph.checkpoint.memory import MemorySaver
        graph = build_conversation_graph(checkpointer=MemorySaver())
        # LangGraph 1.1.3 exposes nodes directly on the compiled graph
        node_names = set(graph.nodes.keys())
        assert "clarify" in node_names
        assert "distribute" in node_names
