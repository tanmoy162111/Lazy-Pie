"""Integration tests for the AI Company system."""
import pytest
import asyncio
from datetime import datetime

from agents.base import AgentState, Task, Priority
from agents.ceo import create_ceo_agent
from agents.c_suite import create_all_c_suite
from agents.engineering import create_engineering_team
from agents.sales import create_sales_team
from agents.operations import create_operations_team, create_product_team
from services.obsidian_service import create_obsidian_service
from services.model_router import ModelRouter, TaskType
from services.skillshop import create_skillshop, SkillCategory
from services.self_learning import create_self_learning, Feedback
from services.notification_service import create_notification_service
from tools.proposal_generator import create_proposal_generator, ProposalStatus
from messages.protocol import create_message_protocol, MessageType


@pytest.fixture
def temp_vault(tmp_path):
    return tmp_path / "vault"


@pytest.mark.asyncio
class TestFullIntegration:
    async def test_ceo_to_c_suite_flow(self):
        ceo = await create_ceo_agent()
        c_suite = await create_all_c_suite()
        
        ceo_status = await ceo.get_company_status()
        assert ceo_status["departments"] == 3
        
        for role, _ in c_suite.items():
            assert c_suite[role].state == AgentState.IDLE
    
    async def test_department_hierarchy(self):
        engineering = await create_engineering_team()
        sales = await create_sales_team()
        operations = await create_operations_team()
        
        assert len(engineering) > 0
        assert len(sales) > 0
        assert len(operations) > 0
        
        assert "director" in engineering
        assert "director" in sales
    
    async def test_model_routing(self):
        router = ModelRouter()
        
        assert router.classify_task("Build API") == TaskType.CODE
        assert router.classify_task("Analyze strategy") == TaskType.REASONING
    
    async def test_skillshop_flow(self):
        shop = await create_skillshop()
        
        available = shop.get_available_skills()
        assert len(available) > 0
        
        request = await shop.request_skill("api_development", "backend.1", "Need to build APIs")
        assert request["status"] == "pending_approval"
    
    async def test_self_learning_flow(self):
        learning = await create_self_learning()
        
        feedback = Feedback(
            agent_id="test.agent",
            content="Good performance",
            score=0.85,
            source="review"
        )
        
        result = await learning.record_feedback(feedback)
        assert result["status"] == "recorded"
        
        performance = await learning.get_agent_performance("test.agent")
        assert performance["average_score"] == 0.85
    
    async def test_proposal_flow(self):
        generator = await create_proposal_generator()
        
        proposal = await generator.generate_proposal(
            project_title="Build Website",
            project_description="Need a React website",
            skills_required=["React", "TypeScript"],
            budget="$2000"
        )
        
        assert proposal.status == ProposalStatus.DRAFT
        
        await generator.update_proposal_status(proposal.id, ProposalStatus.PENDING_APPROVAL)
        pending = generator.get_pending_proposals()
        assert len(pending) > 0
    
    async def test_notification_flow(self):
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker
        from db.schema import Base, WorkflowRun, db_session

        engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(engine)
        sf = sessionmaker(bind=engine)

        # Create a workflow run to associate the approval gate with
        with db_session(sf) as s:
            wf = WorkflowRun(workflow_type="proposal", state="AWAITING_APPROVAL", triggered_by="board")
            s.add(wf)
            s.flush()
            wf_id = wf.id

        service = await create_notification_service(session_factory=sf)

        request = await service.request_approval(
            workflow_run_id=wf_id,
            gate_id="gate_proposal_1",
            payload={"title": "Build Website", "budget": "$2000"},
        )

        assert request["gate_id"] == "gate_proposal_1"

        result = await service.approve_item("gate_proposal_1", approved=True)
        assert result["consumed_at"] is not None
    
    async def test_message_protocol(self):
        protocol = await create_message_protocol()
        
        async def handler(msg):
            pass
        
        protocol.register_handler("cto", handler)
        
        pending = protocol.get_pending_messages("cto")
        assert isinstance(pending, list)
    
    async def test_end_to_end_workflow(self):
        ceo = await create_ceo_agent()
        c_suite = await create_all_c_suite()
        
        task = Task(
            id=1,
            title="distribute directive",
            description="Build 50 AI agents",
            priority=Priority.HIGH
        )
        
        result = await ceo.execute_task(task)
        assert result.success is True
        
        reports = await ceo._aggregate_reports()
        assert len(reports) == 3


@pytest.mark.asyncio
class TestCrossComponent:
    async def test_all_departments_have_base_agent(self):
        engineering = await create_engineering_team()
        sales = await create_sales_team()
        
        for team in [engineering, sales]:
            for agent_id, agent in team.items():
                assert agent.agent_id is not None
                assert agent.name is not None
    
    async def test_skills_across_teams(self):
        shop = await create_skillshop()
        
        technical = shop.get_skills_by_category(SkillCategory.TECHNICAL)
        assert len(technical) > 0
        
        business = shop.get_skills_by_category(SkillCategory.BUSINESS)
        assert len(business) > 0
    
    async def test_feedback_loop(self):
        learning = await create_self_learning()
        
        agents = ["engineer.1", "designer.1", "sales.1"]
        
        for i, agent_id in enumerate(agents):
            feedback = Feedback(
                agent_id=agent_id,
                content=f"Performance review {i}",
                score=0.7 + (i * 0.1),
                source="manager"
            )
            await learning.record_feedback(feedback)
        
        metrics = await learning.get_all_metrics()
        assert metrics["agents_tracked"] == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])