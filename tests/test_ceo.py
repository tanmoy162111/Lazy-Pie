import pytest
import asyncio
from datetime import datetime
from agents.ceo import (
    CEOAgent, create_ceo_agent, create_ceo_graph, CEOMessageHandler,
    CompanyState, Directive, Task, AgentState, Priority
)


@pytest.fixture
async def ceo_agent():
    return await create_ceo_agent()


@pytest.mark.asyncio
class TestCEOAgent:
    async def test_create_ceo(self):
        ceo = await create_ceo_agent()
        
        assert ceo.agent_id == "ceo"
        assert ceo.name == "AI CEO"
        assert ceo.role == "ceo"
        assert ceo.model_preference == "gemma4:e2b"
    
    async def test_get_company_status(self, ceo_agent):
        status = await ceo_agent.get_company_status()
        
        assert status["agent_id"] == "ceo"
        assert status["departments"] == 3
        assert "directives_processed" in status
    
    async def test_create_directive(self, ceo_agent):
        directive = await ceo_agent.create_directive("Build the company", "board")
        
        assert directive.id == 1
        assert directive.content == "Build the company"
        assert directive.source == "board"
        assert directive.status == "pending"
    
    async def test_distribute_directive(self, ceo_agent):
        task = Task(
            id=1,
            title="distribute directive",
            description="Build 50 AI agents",
            priority=Priority.HIGH
        )
        
        result = await ceo_agent.execute_task(task)
        
        assert result.success is True
        assert "directive_id" in result.output
        assert "distributed_to" in result.output
        assert len(result.output["distributed_to"]) == 3
    
    async def test_aggregate_reports(self, ceo_agent):
        task = Task(
            id=2,
            title="aggregate reports",
            description="Get department reports"
        )
        
        result = await ceo_agent.execute_task(task)
        
        assert result.success is True
        assert isinstance(result.output, list)
        assert len(result.output) == 3
    
    async def test_pending_approvals(self, ceo_agent):
        await ceo_agent.add_pending_approval({
            "id": 1,
            "type": "proposal",
            "content": "Build a website"
        })
        
        approvals = ceo_agent._get_pending_approvals()
        
        assert len(approvals) == 1
        assert approvals[0]["id"] == 1
    
    async def test_approve_item(self, ceo_agent):
        await ceo_agent.add_pending_approval({
            "id": 1,
            "type": "proposal",
            "content": "Build a website"
        })
        
        result = await ceo_agent.approve_item(1, approved=True)
        
        assert result["approved"] is True
        assert result["approved_at"] is not None
    
    async def test_c_suite_list(self, ceo_agent):
        assert "cto" in ceo_agent._c_suite
        assert "cfo" in ceo_agent._c_suite
        assert "cro" in ceo_agent._c_suite


@pytest.mark.asyncio
class TestCEOMessageHandler:
    def test_format_directive_message(self):
        directive = Directive(
            id=1,
            content="Build AI company",
            source="board"
        )
        
        message = CEOMessageHandler.format_directive_message(directive)
        
        assert "Directive" in message
        assert "Build AI company" in message
        assert "board" in message.lower()
    
    def test_format_status_report(self):
        from agents.base import StatusReport
        
        report = StatusReport(
            agent_id="cto",
            status=AgentState.IDLE,
            message="All systems operational",
            tasks_completed=5,
            tasks_pending=2
        )
        
        message = CEOMessageHandler.format_status_report(report)
        
        assert "cto" in message
        assert "All systems operational" in message


class TestCEOGraph:
    @pytest.mark.asyncio
    async def test_create_graph(self):
        from langgraph.checkpoint.memory import MemorySaver
        
        checkpointer = MemorySaver()
        graph = create_ceo_graph(checkpointer=checkpointer)
        
        assert graph is not None
    
    @pytest.mark.asyncio
    async def test_graph_execution(self):
        from langgraph.checkpoint.memory import MemorySaver
        
        checkpointer = MemorySaver()
        graph = create_ceo_graph(checkpointer=checkpointer)
        
        initial_state: CompanyState = {
            "current_directives": [
                Directive(id=1, content="Test directive", source="board")
            ],
            "directive_history": [],
            "agent_states": {},
            "pending_proposals": [],
            "active_projects": [],
            "department_reports": [],
            "message_queue": [],
            "c_suite_reports": [],
            "feedback_logs": []
        }
        
        result = await graph.ainvoke(initial_state, config={"configurable": {"thread_id": "test"}})
        
        assert "directive_history" in result