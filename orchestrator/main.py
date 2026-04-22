from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from .config import settings
from .models import HealthResponse, ProjectCreateRequest, ApprovalRequest
from .health import health_service
from .services.watchdog import watchdog
from .routes import projects, checkpoints, tasks, bizdev, chat, agents

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Solo AI Company Orchestrator")
    logger.info(f"Projects directory: {settings.projects_dir}")

    await watchdog.start()

    # Start the agent system
    from agents.system import agent_system
    await agent_system.start()
    logger.info("Agent system started")

    yield

    await agent_system.stop()
    await watchdog.stop()
    logger.info("Shutting down Solo AI Company Orchestrator")


app = FastAPI(
    title="Solo AI Company Orchestrator",
    description="API for autonomous AI software company",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:80"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/projects", tags=["projects"])
app.include_router(checkpoints.router, prefix="/checkpoints", tags=["checkpoints"])
app.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
app.include_router(bizdev.router, prefix="/bizdev", tags=["bizdev"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(agents.router, prefix="/agents", tags=["agents"])


@app.get("/health", response_model=HealthResponse)
async def health():
    watchdog_status = watchdog.get_status()
    checkpoint_paused = "ram" if watchdog_status.get("is_paused") else None
    return health_service.get_health(checkpoint_paused=checkpoint_paused)


@app.get("/")
async def root():
    return {
        "name": "Solo AI Company",
        "version": "2.0.0",
        "status": "running",
    }
