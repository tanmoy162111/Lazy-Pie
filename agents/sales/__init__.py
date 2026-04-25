from typing import Optional
from datetime import datetime
import logging

from config.settings import settings
from agents.base import BaseAgent, HierarchicalAgent, Task, TaskResult, AgentState, Priority

logger = logging.getLogger(__name__)


class SalesDirector(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="sales.director",
            name="Sales Director",
            role="director",
            department="Sales",
            manager_id="cro",
            model_preference=settings.model_reasoning,
            session_factory=session_factory,
        )
        self._teams = {
            "bd": ["sales.bd.lead"],
            "account": ["sales.account.lead"],
            "salesops": ["sales.salesops.lead"]
        }
        self._leads_generated = 0
    
    async def _execute(self, task: Task) -> dict:
        logger.info(f"Sales Director processing: {task.title}")
        return {
            "department": "Sales",
            "task": task.title,
            "status": "assigned"
        }
    
    def get_metrics(self) -> dict:
        return {"leads_generated": self._leads_generated}


class BDLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="sales.bd.lead",
            name="BD Lead",
            role="lead",
            department="Sales",
            manager_id="sales.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
        self._discovered_projects = []
    
    async def _execute(self, task: Task) -> dict:
        return {
            "team": "BD",
            "task": task.title,
            "projects_found": len(self._discovered_projects)
        }


class AccountManager(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="sales.account.lead",
            name="Account Manager",
            role="lead",
            department="Sales",
            manager_id="sales.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
        self._accounts = []
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Account Management", "task": task.title}


class SalesOps(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="sales.salesops.lead",
            name="SalesOps Lead",
            role="lead",
            department="Sales",
            manager_id="sales.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
        self._pipelines = []
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "SalesOps", "task": task.title}


class MarketingDirector(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="marketing.director",
            name="Marketing Director",
            role="director",
            department="Marketing",
            manager_id="cro",
            model_preference=settings.model_reasoning,
            session_factory=session_factory,
        )
        self._teams = {
            "content": ["marketing.content.lead"],
            "growth": ["marketing.growth.lead"],
            "brand": ["marketing.brand.lead"]
        }
    
    async def _execute(self, task: Task) -> dict:
        return {"department": "Marketing", "task": task.title}


class ContentLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="marketing.content.lead",
            name="Content Lead",
            role="lead",
            department="Marketing",
            manager_id="marketing.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Content", "task": task.title}


class GrowthLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="marketing.growth.lead",
            name="Growth Lead",
            role="lead",
            department="Marketing",
            manager_id="marketing.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Growth", "task": task.title}


class BrandLead(BaseAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="marketing.brand.lead",
            name="Brand Lead",
            role="lead",
            department="Marketing",
            manager_id="marketing.director",
            model_preference=settings.model_quick,
            session_factory=session_factory,
        )
    
    async def _execute(self, task: Task) -> dict:
        return {"team": "Brand", "task": task.title}


async def create_sales_team(session_factory=None):
    return {
        "director": SalesDirector(session_factory=session_factory),
        "bd.lead": BDLead(session_factory=session_factory),
        "account.lead": AccountManager(session_factory=session_factory),
        "salesops.lead": SalesOps(session_factory=session_factory),
    }


async def create_marketing_team(session_factory=None):
    return {
        "director": MarketingDirector(session_factory=session_factory),
        "content.lead": ContentLead(session_factory=session_factory),
        "growth.lead": GrowthLead(session_factory=session_factory),
        "brand.lead": BrandLead(session_factory=session_factory),
    }


if __name__ == "__main__":
    import asyncio
    
    async def main():
        sales = await create_sales_team()
        marketing = await create_marketing_team()
        print(f"Sales: {len(sales)} agents, Marketing: {len(marketing)} agents")
    
    asyncio.run(main())