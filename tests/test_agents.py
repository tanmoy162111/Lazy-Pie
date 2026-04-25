import asyncio
import pytest
from datetime import datetime
from agents.base import (
    BaseAgent, HierarchicalAgent, create_agent,
    Directive, Task, StatusReport, TaskResult, Feedback,
    AgentState, Priority
)


class TestBaseAgent:
    def test_create_agent(self):
        agent = BaseAgent(
            agent_id="test.agent",
            name="Test Agent",
            role="tester",
            department="Testing"
        )
        
        assert agent.agent_id == "test.agent"
        assert agent.name == "Test Agent"
        assert agent.role == "tester"
        assert agent.state == AgentState.IDLE
    
    def test_agent_has_subordinates(self):
        agent = BaseAgent(
            agent_id="manager",
            name="Manager",
            role="manager"
        )
        
        agent.add_subordinate("worker1")
        agent.add_subordinate("worker2")
        
        assert len(agent.subordinates) == 2
        assert "worker1" in agent.subordinates
    
    @pytest.mark.asyncio
    async def test_receive_directive(self):
        agent = BaseAgent(
            agent_id="ceo",
            name="CEO",
            role="ceo"
        )
        
        directive = Directive(
            id=1,
            content="Build the company",
            source="board"
        )
        
        result = await agent.receive_directive(directive)
        
        assert result is True
        history = agent.get_history()
        assert len(history) == 1
        assert history[0]["type"] == "directive"
    
    @pytest.mark.asyncio
    async def test_execute_task(self):
        class TestAgent(BaseAgent):
            async def _execute(self, task: Task):
                return f"Completed: {task.title}"
        
        agent = TestAgent(
            agent_id="test",
            name="Test",
            role="tester"
        )
        
        task = Task(id=1, title="Test Task", description="A test")
        result = await agent.execute_task(task)
        
        assert result.success is True
        assert "Completed" in result.output
        assert agent.state == AgentState.IDLE
    
    @pytest.mark.asyncio
    async def test_execute_task_error(self):
        class FailingAgent(BaseAgent):
            async def _execute(self, task: Task):
                raise ValueError("Task failed")
        
        agent = FailingAgent(
            agent_id="fail",
            name="Fail",
            role="tester"
        )
        
        task = Task(id=1, title="Fail Task", description="Will fail")
        result = await agent.execute_task(task)
        
        assert result.success is False
        assert "Task failed" in result.error
        assert agent.state == AgentState.ERROR
    
    @pytest.mark.asyncio
    async def test_report_status(self):
        agent = BaseAgent(
            agent_id="test",
            name="Test",
            role="tester"
        )
        
        status = await agent.report_status()
        
        assert status.agent_id == "test"
        assert status.status == AgentState.IDLE
    
    @pytest.mark.asyncio
    async def test_learn(self):
        agent = BaseAgent(
            agent_id="test",
            name="Test",
            role="tester"
        )
        
        feedback = Feedback(
            agent_id="test",
            content="Good job",
            score=0.9,
            source="manager"
        )
        
        result = await agent.learn(feedback)
        
        assert result is True
        history = agent.get_history()
        assert history[0]["type"] == "feedback"
        assert history[0]["score"] == 0.9
    
    @pytest.mark.asyncio
    async def test_busy_state(self):
        class TestAgent(BaseAgent):
            async def _execute(self, task: Task):
                await asyncio.sleep(0.1)
                return "done"
        
        agent = TestAgent(
            agent_id="test",
            name="Test",
            role="tester"
        )
        
        task = Task(id=1, title="Task", description="Task")
        result = await agent.execute_task(task)
        
        assert agent.state == AgentState.IDLE


class TestHierarchicalAgent:
    def test_create_hierarchical_agent(self):
        agent = HierarchicalAgent(
            agent_id="cto",
            name="CTO",
            role="cto",
            department="Engineering"
        )
        
        assert agent.agent_id == "cto"
        assert isinstance(agent, BaseAgent)
    
    def test_add_report(self):
        agent = HierarchicalAgent(
            agent_id="ceo",
            name="CEO",
            role="ceo"
        )
        
        agent.add_report("engineering.lead")
        agent.add_report("sales.lead")
        
        assert len(agent.reports) == 2
    
    @pytest.mark.asyncio
    async def test_aggregate_reports(self):
        agent = HierarchicalAgent(
            agent_id="cto",
            name="CTO",
            role="cto",
            department="Engineering"
        )
        
        agent.add_report("engineer1")
        agent.add_report("engineer2")
        
        report = await agent.aggregate_reports()
        
        assert report.department == "Engineering"
        assert report.head_id == "cto"


class TestCreateAgent:
    def test_create_ceo_agent(self):
        agent = create_agent(
            agent_id="ceo",
            name="CEO",
            role="ceo"
        )
        
        assert isinstance(agent, HierarchicalAgent)
        assert agent.model_preference == "gemma4:e2b"
    
    def test_create_regular_agent(self):
        agent = create_agent(
            agent_id="engineer",
            name="Engineer",
            role="engineer",
            department="Engineering"
        )
        
        assert isinstance(agent, BaseAgent)
        assert not isinstance(agent, HierarchicalAgent)


class TestDirectives:
    def test_create_directive(self):
        directive = Directive(
            id=1,
            content="Build AI company",
            source="board"
        )
        
        assert directive.id == 1
        assert directive.content == "Build AI company"
        assert directive.source == "board"
        assert directive.status == "pending"
    
    def test_directive_status_update(self):
        directive = Directive(
            id=1,
            content="Build AI company",
            source="board"
        )
        
        directive.status = "in_progress"
        assert directive.status == "in_progress"


class TestTasks:
    def test_create_task(self):
        task = Task(
            id=1,
            title="Build API",
            description="Create REST API"
        )
        
        assert task.id == 1
        assert task.title == "Build API"
        assert task.status == "pending"
        assert task.priority == Priority.NORMAL