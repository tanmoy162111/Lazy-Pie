import pytest
import asyncio
from agents.c_suite import (
    CTOAgent, CFOAgent, CROAgent,
    create_cto_agent, create_cfo_agent, create_cro_agent, create_all_c_suite,
    Task, AgentState, Priority
)


@pytest.fixture
async def cto():
    return await create_cto_agent()


@pytest.fixture
async def cfo():
    return await create_cfo_agent()


@pytest.fixture
async def cro():
    return await create_cro_agent()


class TestCTOAgent:
    async def test_create_cto(self, cto):
        assert cto.agent_id == "cto"
        assert cto.name == "AI CTO"
        assert cto.role == "cto"
        assert cto.department == "Engineering"
    
    async def test_engineering_leads(self, cto):
        assert len(cto._engineering_leads) == 6
    
    async def test_handle_engineering_task(self, cto):
        task = Task(
            id=1,
            title="Build new engineering feature",
            description="Create new API endpoint",
            priority=Priority.HIGH
        )
        
        result = await cto.execute_task(task)
        
        assert result.success is True
        assert result.output["department"] == "engineering"
    
    async def test_department_status(self, cto):
        status = await cto.get_department_status()
        
        assert status.department == "Engineering"
        assert status.head_id == "cto"


class TestCFOAgent:
    async def test_create_cfo(self, cfo):
        assert cfo.agent_id == "cfo"
        assert cfo.name == "AI CFO"
        assert cfo.role == "cfo"
        assert cfo.department == "Finance"
    
    async def test_budget_allocation(self, cfo):
        task = Task(
            id=1,
            title="Allocate budget",
            description="Budget for new project"
        )
        
        result = await cfo.execute_task(task)
        
        assert result.success is True
        assert result.output["budget_allocated"] > 0
    
    async def test_budget_status(self, cfo):
        status = cfo.get_budget_status()
        
        assert "allocated" in status
        assert "spent" in status
        assert "remaining" in status


class TestCROAgent:
    async def test_create_cro(self, cro):
        assert cro.agent_id == "cro"
        assert cro.name == "AI CRO"
        assert cro.role == "cro"
        assert cro.department == "Sales"
    
    async def test_sales_targets(self, cro):
        task = Task(
            id=1,
            title="New sales target",
            description="Target enterprise clients"
        )
        
        result = await cro.execute_task(task)
        
        assert result.success is True
        assert result.output["sales_targets"] > 0
    
    async def test_sales_status(self, cro):
        status = cro.get_sales_status()
        
        assert "active_targets" in status
        assert "proposals_submitted" in status


class TestCreateAllCSuite:
    @pytest.mark.asyncio
    async def test_create_all_c_suite(self):
        c_suite = await create_all_c_suite()
        
        assert len(c_suite) == 3
        assert "cto" in c_suite
        assert "cfo" in c_suite
        assert "cro" in c_suite
    
    @pytest.mark.asyncio
    async def test_all_have_report_method(self):
        c_suite = await create_all_c_suite()
        
        for role, agent in c_suite.items():
            assert hasattr(agent, "get_department_status")
    
    @pytest.mark.asyncio
    async def test_all_have_model_preference(self):
        c_suite = await create_all_c_suite()
        
        for agent in c_suite.values():
            assert agent.model_preference == "gemma4:e2b"