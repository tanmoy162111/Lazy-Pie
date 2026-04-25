from typing import Optional, Any
from pydantic import Field
from datetime import datetime
import logging

from agents.base import HierarchicalAgent, Task, TaskResult, DepartmentReport, AgentState, Priority
from config.settings import settings

logger = logging.getLogger(__name__)


CTO_PROMPT = """You are the CTO (Chief Technology Officer) of an AI-powered software company.

Your responsibilities:
1. Oversee Engineering and Product departments
2. Technical strategy and architecture
3. Code quality and best practices
4. Technology stack decisions
5. Report to CEO

Departments you manage:
- Engineering: Frontend, Backend, DevOps, QA, Security, Mobile
- Product: Design, Research, Analytics

When receiving directives from CEO:
- Parse technical requirements
- Distribute to appropriate engineering leads
- Ensure quality and timely delivery"""


class CTOAgent(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="cto",
            name="AI CTO",
            role="cto",
            department="Engineering",
            model_preference=settings.model_reasoning,
            session_factory=session_factory,
        )
        self._departments = ["engineering", "product"]
        self._engineering_leads = [
            "engineering.frontend.lead",
            "engineering.backend.lead",
            "engineering.devops.lead",
            "engineering.qa.lead",
            "engineering.security.lead",
            "engineering.mobile.lead"
        ]
    
    async def _execute(self, task: Task) -> Any:
        if "engineering" in task.title.lower() or "technical" in task.title.lower():
            return await self._handle_engineering_task(task)
        elif "product" in task.title.lower():
            return await self._handle_product_task(task)
        else:
            return {"status": "task executed", "task": task.title}
    
    async def _handle_engineering_task(self, task: Task) -> dict:
        return {
            "department": "engineering",
            "task": task.title,
            "distributed_to": self._engineering_leads,
            "status": "distributed"
        }
    
    async def _handle_product_task(self, task: Task) -> dict:
        return {
            "department": "product",
            "task": task.title,
            "status": "in_progress"
        }
    
    async def get_department_status(self) -> DepartmentReport:
        return DepartmentReport(
            department="Engineering",
            head_id=self.agent_id,
            status=self.state,
            tasks_completed=0,
            tasks_pending=len(self._engineering_leads)
        )


CFO_PROMPT = """You are the CFO (Chief Financial Officer) of an AI-powered software company.

Your responsibilities:
1. Financial strategy and planning
2. Budget allocation
3. Resource management
4. Report to CEO

Departments you manage:
- Finance: Budget, Accounting
- Operations: HR, Legal, Facilities

When receiving directives from CEO:
- Analyze financial implications
- Allocate budget
- Report financial status"""


class CFOAgent(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="cfo",
            name="AI CFO",
            role="cfo",
            department="Finance",
            model_preference=settings.model_reasoning,
            session_factory=session_factory,
        )
        self._departments = ["finance", "operations"]
        self._budget_allocated = 0
        self._spending = 0
    
    async def _execute(self, task: Task) -> Any:
        if "budget" in task.title.lower() or "financial" in task.title.lower():
            return await self._handle_financial_task(task)
        elif "resource" in task.title.lower() or "operations" in task.title.lower():
            return await self._handle_operations_task(task)
        else:
            return {"status": "task executed", "task": task.title}
    
    async def _handle_financial_task(self, task: Task) -> dict:
        self._budget_allocated += 10000
        
        return {
            "department": "finance",
            "task": task.title,
            "budget_allocated": self._budget_allocated,
            "status": "processed"
        }
    
    async def _handle_operations_task(self, task: Task) -> dict:
        return {
            "department": "operations",
            "task": task.title,
            "status": "in_progress"
        }
    
    async def get_department_status(self) -> DepartmentReport:
        return DepartmentReport(
            department="Finance",
            head_id=self.agent_id,
            status=self.state,
            tasks_completed=0,
            tasks_pending=0
        )
    
    def get_budget_status(self) -> dict:
        return {
            "allocated": self._budget_allocated,
            "spent": self._spending,
            "remaining": self._budget_allocated - self._spending
        }


CRO_PROMPT = """You are the CRO (Chief Revenue Officer) of an AI-powered software company.

Your responsibilities:
1. Revenue generation strategy
2. Business development
3. Client relationships
4. Report to CEO

Departments you manage:
- Sales: BD, Account Management, SalesOps
- Marketing: Content, Growth, Brand

When receiving directives from CEO:
- Analyze revenue opportunities
- Distribute sales targets
- Report revenue status"""


class CROAgent(HierarchicalAgent):
    def __init__(self, session_factory=None):
        super().__init__(
            agent_id="cro",
            name="AI CRO",
            role="cro",
            department="Sales",
            model_preference=settings.model_reasoning,
            session_factory=session_factory,
        )
        self._departments = ["sales", "marketing"]
        self._sales_targets = []
        self._proposals_submitted = 0
    
    async def _execute(self, task: Task) -> Any:
        if "sales" in task.title.lower() or "revenue" in task.title.lower():
            return await self._handle_sales_task(task)
        elif "marketing" in task.title.lower() or "growth" in task.title.lower():
            return await self._handle_marketing_task(task)
        else:
            return {"status": "task executed", "task": task.title}
    
    async def _handle_sales_task(self, task: Task) -> dict:
        self._sales_targets.append(task.title)
        
        return {
            "department": "sales",
            "task": task.title,
            "sales_targets": len(self._sales_targets),
            "status": "processed"
        }
    
    async def _handle_marketing_task(self, task: Task) -> dict:
        return {
            "department": "marketing",
            "task": task.title,
            "status": "in_progress"
        }
    
    async def get_department_status(self) -> DepartmentReport:
        return DepartmentReport(
            department="Sales",
            head_id=self.agent_id,
            status=self.state,
            tasks_completed=0,
            tasks_pending=len(self._sales_targets)
        )
    
    def get_sales_status(self) -> dict:
        return {
            "active_targets": len(self._sales_targets),
            "proposals_submitted": self._proposals_submitted
        }


async def create_cto_agent(session_factory=None) -> CTOAgent:
    return CTOAgent(session_factory=session_factory)


async def create_cfo_agent(session_factory=None) -> CFOAgent:
    return CFOAgent(session_factory=session_factory)


async def create_cro_agent(session_factory=None) -> CROAgent:
    return CROAgent(session_factory=session_factory)


async def create_all_c_suite(session_factory=None):
    return {
        "cto": await create_cto_agent(session_factory),
        "cfo": await create_cfo_agent(session_factory),
        "cro": await create_cro_agent(session_factory)
    }


if __name__ == "__main__":
    import asyncio
    
    async def main():
        c_suite = await create_all_c_suite()
        
        for role, agent in c_suite.items():
            status = await agent.get_department_status()
            print(f"{role}: {status.department} - {status.status.value}")
    
    asyncio.run(main())