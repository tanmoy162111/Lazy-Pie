import asyncio
import logging
import pathlib
import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import sessionmaker
from starlette.middleware.base import BaseHTTPMiddleware

from config.settings import settings
from api.routers.agents import router as agents_router
from api.routers.agents import stream_router
from api.routers.approvals import router as approvals_router
from api.routers.chat import router as chat_router
from api.routers.directives import router as directives_router
from api.routers.logs import router as logs_router
from api.routers.tasks import router as tasks_router
from api.routers.workflows import router as workflows_router
from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from db.schema import get_engine, init_db, prune_agent_events

logger = logging.getLogger(__name__)

_PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent


def _configure_structlog():
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
    )


class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        rid = str(uuid.uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=rid)
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid
        return response


_configure_structlog()


def create_app(db_path: str = "lazy_pie.db") -> FastAPI:
    engine = get_engine(db_path)
    # Run Alembic migrations before init_db for non-memory databases
    if db_path != ":memory:":
        cfg = AlembicConfig(str(_PROJECT_ROOT / "alembic.ini"))
        cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")
        alembic_command.upgrade(cfg, "head")
    init_db(engine)   # still called — handles :memory: test case via create_all
    session_factory = sessionmaker(bind=engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        async def prune_loop():
            while True:
                await asyncio.sleep(6 * 3600)
                try:
                    prune_agent_events(session_factory)
                except Exception as e:
                    logger.warning(f"prune error: {e}")

        asyncio.create_task(prune_loop())

        # CEO agent (non-orchestrator chat path)
        if db_path != ":memory:":
            try:
                from agents.ceo import build_conversation_graph, create_ceo_agent
                ceo = await create_ceo_agent(db_path=db_path)
                ceo.conversation_graph = build_conversation_graph(
                    checkpointer=ceo.checkpointer,
                    session_factory=session_factory,
                )
                app.state.ceo_agent = ceo
            except Exception as e:
                logger.warning(f"CEO agent init failed: {e}")
                app.state.ceo_agent = None
        else:
            app.state.ceo_agent = None

        # CompanyOrchestrator — always init, even if bootstrap_agents fails
        from orchestrator import CompanyOrchestrator
        registry = {}
        try:
            from agents.main import bootstrap_agents
            agent_dict = await bootstrap_agents(session_factory=session_factory)
            for group in agent_dict.values():
                if isinstance(group, dict):
                    registry.update(group)
        except Exception as e:
            logger.warning(f"bootstrap_agents failed (orchestrator runs with empty registry): {e}")

        orchestrator = CompanyOrchestrator(session_factory=session_factory, agent_registry=registry)
        await orchestrator.resume_incomplete_workflows()
        app.state.orchestrator = orchestrator

        reaper_task = asyncio.create_task(orchestrator.reaper_loop())
        watcher_task = asyncio.create_task(orchestrator.approval_watcher())

        yield

        reaper_task.cancel()
        watcher_task.cancel()
        await asyncio.gather(reaper_task, watcher_task, return_exceptions=True)
        if app.state.ceo_agent is not None:
            await app.state.ceo_agent.close()
        for agent in registry.values():
            close = getattr(agent, "close", None)
            if close is not None:
                await close()

    app = FastAPI(title="Lazy Pie API", lifespan=lifespan)

    # Eager state for routes that run before lifespan (or in tests without lifespan)
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.ceo_agent = None
    app.state.orchestrator = None

    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*", "X-API-Key"],
    )

    app.include_router(directives_router)
    app.include_router(chat_router)
    app.include_router(agents_router)
    app.include_router(stream_router)
    app.include_router(logs_router)
    app.include_router(workflows_router)
    app.include_router(tasks_router)
    app.include_router(approvals_router)

    log = structlog.get_logger()

    @app.exception_handler(Exception)
    async def generic_handler(request: Request, exc: Exception):
        log.error("unhandled_exception", exc_type=type(exc).__name__, exc_info=True)
        return JSONResponse(status_code=500, content={"error": "Internal server error"})

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
