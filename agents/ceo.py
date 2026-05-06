import asyncio
import logging
from datetime import UTC, datetime
from typing import Annotated, Any, TypedDict

import httpx
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.types import interrupt
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from agents.base import (
    AgentState,
    DepartmentReport,
    Directive,
    HierarchicalAgent,
    Priority,
    StatusReport,
    Task,
)
from config.settings import settings
from db.schema import DirectiveRecord, db_session

logger = logging.getLogger(__name__)


class CompanyState(TypedDict):
    current_directives: list[Directive]
    directive_history: list[Directive]
    agent_states: dict[str, str]
    pending_proposals: list[dict]
    active_projects: list[dict]
    department_reports: list[DepartmentReport]
    message_queue: list[dict]
    c_suite_reports: list[dict]
    feedback_logs: list[dict]


class CEOSystemPrompt:
    SYSTEM_PROMPT = """You are the CEO of an AI-powered software company. You manage 50 agents across multiple departments.

Your responsibilities:
1. Receive vision and directives from the Board of Directors
2. Distribute directives to C-suite (CTO, CFO, CRO)
3. Aggregate reports from C-suite
4. Ensure company goals are met
5. Report back to the Board

Company Structure:
- CEO (You)
- CTO: Engineering, Product
- CFO: Finance, Operations
- CRO: Sales, Marketing

Communication Protocol:
- Board → CEO: Strategic directives
- CEO → C-Suite: Operational directives with deadlines
- C-Suite → CEO: Status reports
- CEO → Board: Company status updates

Always maintain professionalism and focus on company success."""


class ConversationState(TypedDict):
    messages: Annotated[list, add_messages]
    turn_count: int
    directive_ready: bool


def _make_llm():
    return ChatOllama(
        model=settings.model_reasoning,
        client_kwargs={"timeout": settings.ollama_timeout},
    )


_llm_retry = retry(
    retry=retry_if_exception_type((httpx.ConnectError, httpx.ReadTimeout, asyncio.TimeoutError)),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    stop=stop_after_attempt(settings.ollama_max_retries),
    reraise=True,
)


_CLARIFY_PROMPT = """You are the CEO of an AI company. A board member has given you an idea.
Ask ONE focused clarifying question to better understand scope, priority, or constraints.
Keep the question concise (1-2 sentences). Do not explain why you are asking.
Respond with only the question."""

_DISTRIBUTE_PROMPT = """You are the CEO. Based on the conversation history, summarize the core
directive in one clear sentence starting with an action verb (e.g. 'Build', 'Research', 'Launch').
Respond with only the directive sentence."""


def should_clarify_router(state: ConversationState) -> str:
    if state.get("turn_count", 0) >= 5 or state.get("directive_ready", False):
        return "distribute"
    return "clarify"


def build_conversation_graph(checkpointer=None, session_factory=None):
    def clarify(state: ConversationState) -> ConversationState:
        llm = _make_llm()

        @_llm_retry
        def _invoke():
            return llm.invoke([SystemMessage(content=_CLARIFY_PROMPT)] + state.get("messages", []))

        question = _invoke()
        answer = interrupt(question.content)
        return {
            "messages": [
                AIMessage(content=question.content),
                HumanMessage(content=str(answer)),
            ],
            "turn_count": state.get("turn_count", 0) + 1,
        }

    def distribute(state: ConversationState) -> ConversationState:
        llm = _make_llm()
        messages = state.get("messages", [])

        @_llm_retry
        def _invoke():
            return llm.invoke([SystemMessage(content=_DISTRIBUTE_PROMPT)] + messages)

        directive_msg = _invoke()
        directive_content = directive_msg.content

        if session_factory:
            try:
                with db_session(session_factory) as session:
                    session.add(DirectiveRecord(content=directive_content, source="ceo_graph", status="pending"))
            except Exception as e:
                logger.warning(f"Failed to persist directive from graph: {e}")

        return {"messages": [AIMessage(content=f"Directive created: {directive_content}")]}

    workflow = StateGraph(ConversationState)
    workflow.add_node("clarify", clarify)
    workflow.add_node("distribute", distribute)
    workflow.add_edge(START, "clarify")
    workflow.add_conditional_edges("clarify", should_clarify_router)
    workflow.add_edge("distribute", END)

    return workflow.compile(checkpointer=checkpointer)


class CEOAgent(HierarchicalAgent):
    def __init__(self, checkpointer=None, session_factory=None):
        super().__init__(
            agent_id="ceo",
            name="AI CEO",
            role="ceo",
            department="Executive",
            model_preference=settings.model_reasoning
        )
        self.checkpointer = checkpointer or MemorySaver()
        self._session_factory = session_factory
        self._c_suite = ["cto", "cfo", "cro"]
        self._pending_approvals: list[dict] = []
        self._directive_count = self._load_directive_count()

    def _load_directive_count(self) -> int:
        if not self._session_factory:
            return 0
        with db_session(self._session_factory) as session:
            return session.query(DirectiveRecord).count()

    async def _execute(self, task: Task) -> Any:
        if task.title.lower() == "distribute directive":
            return await self._distribute_directive(task)
        elif task.title.lower() == "aggregate reports":
            return await self._aggregate_reports()
        elif task.title.lower() == "check pending approvals":
            return self._get_pending_approvals()
        else:
            return {"status": "task executed", "task": task.title}

    async def _distribute_directive(self, task: Task) -> dict:
        directive_id = self._persist_directive(task.description, "board")

        directive = Directive(id=directive_id, content=task.description, source="board")

        distributed_to = []
        for c_suite_id in self._c_suite:
            distributed_to.append(c_suite_id)
            logger.info(f"Distributed directive #{directive.id} to {c_suite_id}")

        return {
            "directive_id": directive.id,
            "content": directive.content,
            "distributed_to": distributed_to,
            "status": "distributed"
        }

    def _persist_directive(self, content: str, source: str) -> int:
        if self._session_factory:
            try:
                with db_session(self._session_factory) as session:
                    record = DirectiveRecord(content=content, source=source, status="pending")
                    session.add(record)
                    session.flush()
                    directive_id = record.id
                self._directive_count = directive_id
                return directive_id
            except Exception as e:
                logger.error(f"Failed to persist directive: {e}")
        self._directive_count += 1
        return self._directive_count

    async def _aggregate_reports(self) -> list[DepartmentReport]:
        reports = []

        for c_suite_id in self._c_suite:
            report = DepartmentReport(
                department=c_suite_id.upper(),
                head_id=c_suite_id,
                status=AgentState.IDLE,
                tasks_completed=0,
                tasks_pending=0
            )
            reports.append(report)

        return reports

    def _get_pending_approvals(self) -> list[dict]:
        return self._pending_approvals.copy()

    async def add_pending_approval(self, item: dict):
        item["created_at"] = datetime.now(UTC).isoformat()
        self._pending_approvals.append(item)

    async def approve_item(self, item_id: int, approved: bool) -> dict:
        for item in self._pending_approvals:
            if item.get("id") == item_id:
                item["approved"] = approved
                item["approved_at"] = datetime.now(UTC).isoformat()
                return item

        return {"error": "Item not found"}

    async def create_directive(self, content: str, source: str = "board") -> Directive:
        directive_id = self._persist_directive(content, source)
        return Directive(id=directive_id, content=content, source=source)

    async def get_company_status(self) -> dict:
        return {
            "agent_id": self.agent_id,
            "name": self.name,
            "state": self.state.value,
            "departments": len(self._c_suite),
            "directives_processed": self._directive_count,
            "pending_approvals": len(self._pending_approvals)
        }

    async def close(self) -> None:
        if hasattr(self, "_db_conn") and self._db_conn is not None:
            await self._db_conn.close()
            self._db_conn = None


class CEOMessageHandler:
    @staticmethod
    def format_directive_message(directive: Directive) -> str:
        return f"""📋 **New Directive from {directive.source.upper()}**

**Content:** {directive.content}

**Status:** {directive.status}
**Created:** {directive.created_at.strftime("%Y-%m-%d %H:%M:%S")}
"""

    @staticmethod
    def format_status_report(status: StatusReport) -> str:
        emoji = "🟢" if status.status == AgentState.IDLE else "🟡" if status.status == AgentState.ACTIVE else "🔴"
        return f"""{emoji} **{status.agent_id}**

{status.message}
Completed: {status.tasks_completed} | Pending: {status.tasks_pending}
"""

    @staticmethod
    def format_department_report(report: DepartmentReport) -> str:
        return f"""## {report.department} Department

**Head:** {report.head_id}
**Status:** {report.status.value}
**Completed:** {report.tasks_completed}
**Pending:** {report.tasks_pending}
"""


def create_ceo_graph(checkpointer=None):
    def process_directive(state: CompanyState) -> CompanyState:
        directives = state.get("current_directives", [])
        processed = []

        for directive in directives:
            processed.append({
                "id": directive.id,
                "content": directive.content,
                "status": "processed"
            })

        return {"directive_history": processed}

    def aggregate_reports(state: CompanyState) -> CompanyState:
        c_suite = state.get("c_suite_reports", [])
        return {"department_reports": c_suite}

    workflow = StateGraph(CompanyState)

    workflow.add_node("process_directive", process_directive)
    workflow.add_node("aggregate_reports", aggregate_reports)

    workflow.add_edge(START, "process_directive")
    workflow.add_edge("process_directive", "aggregate_reports")
    workflow.add_edge("aggregate_reports", END)

    return workflow.compile(checkpointer=checkpointer)


async def create_ceo_agent(session_factory=None, db_path: str = "lazy_pie.db") -> "CEOAgent":
    try:
        import aiosqlite
        from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
        conn = await aiosqlite.connect(db_path)
        checkpointer = AsyncSqliteSaver(conn)
    except ImportError:
        logging.getLogger(__name__).warning(
            "langgraph-checkpoint-sqlite not installed; falling back to MemorySaver"
        )
        conn = None
        checkpointer = MemorySaver()

    ceo = CEOAgent(checkpointer=checkpointer, session_factory=session_factory)
    ceo._db_conn = conn   # so close() can reach it
    create_ceo_graph(checkpointer=checkpointer)
    return ceo


if __name__ == "__main__":
    import asyncio

    async def main():
        ceo = await create_ceo_agent()

        status = await ceo.get_company_status()
        print(f"CEO Status: {status}")

        task = Task(
            id=1,
            title="distribute directive",
            description="Build 50 AI agents",
            priority=Priority.HIGH
        )

        result = await ceo.execute_task(task)
        print(f"Task Result: {result}")

    asyncio.run(main())
