from typing import Optional
import logging

from config.settings import settings
from agents.base import BaseAgent, HierarchicalAgent, Task, AgentState, Priority

logger = logging.getLogger(__name__)


class OperationsDirector(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="operations.director",
            name="Operations Director",
            role="director",
            department="Operations",
            manager_id="cfo",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
        self._teams = {
            "pm": ["operations.pm.lead"],
            "hr": ["operations.hr.lead"],
            "finance": ["operations.finance.lead"],
            "legal": ["operations.legal.lead"]
        }
    
    async def _execute(self, task: Task) -> dict:
        return {"department": "Operations", "task": task.title}


class ProjectManagerLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="operations.pm.lead",
            name="PM Lead",
            role="lead",
            department="Operations",
            manager_id="operations.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
        self._projects = []
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "PM", "task": task.title}


class HRLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="operations.hr.lead",
            name="HR Lead",
            role="lead",
            department="Operations",
            manager_id="operations.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "HR", "task": task.title}


class FinanceLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="operations.finance.lead",
            name="Finance Lead",
            role="lead",
            department="Operations",
            manager_id="operations.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Finance", "task": task.title}


class LegalLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="operations.legal.lead",
            name="Legal Lead",
            role="lead",
            department="Operations",
            manager_id="operations.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Legal", "task": task.title}


class ProductDirector(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="product.director",
            name="Product Director",
            role="director",
            department="Product",
            manager_id="cto",
            model_preference=settings.model_reasoning,
            session_factory=session_factory,
        )
        self._teams = {
            "design": ["product.design.lead"],
            "research": ["product.research.lead"],
            "analytics": ["product.analytics.lead"]
        }
    
    async def _execute(self, task: Task) -> dict:
        return {"department": "Product", "task": task.title}


class DesignLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="product.design.lead",
            name="Design Lead",
            role="lead",
            department="Product",
            manager_id="product.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Design", "task": task.title}


class ResearchLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="product.research.lead",
            name="Research Lead",
            role="lead",
            department="Product",
            manager_id="product.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Research", "task": task.title}


class AnalyticsLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="product.analytics.lead",
            name="Analytics Lead",
            role="lead",
            department="Product",
            manager_id="product.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Analytics", "task": task.title}


async def create_operations_team(session_factory=None):
    return {
        "director": OperationsDirector(session_factory=session_factory),
        "pm.lead": ProjectManagerLead(session_factory=session_factory),
        "hr.lead": HRLead(session_factory=session_factory),
        "finance.lead": FinanceLead(session_factory=session_factory),
        "legal.lead": LegalLead(session_factory=session_factory),
    }


async def create_product_team(session_factory=None):
    return {
        "director": ProductDirector(session_factory=session_factory),
        "design.lead": DesignLead(session_factory=session_factory),
        "research.lead": ResearchLead(session_factory=session_factory),
        "analytics.lead": AnalyticsLead(session_factory=session_factory),
    }


if __name__ == "__main__":
    import asyncio
    
    async def main():
        ops = await create_operations_team()
        product = await create_product_team()
        print(f"Operations: {len(ops)} agents, Product: {len(product)} agents")
    
    asyncio.run(main())