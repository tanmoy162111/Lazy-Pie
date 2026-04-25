import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from db.schema import init_db, prune_agent_events, get_session
from sqlalchemy.orm import sessionmaker
from api.routers.directives import router as directives_router

logger = logging.getLogger(__name__)


def create_app(db_path: str = "lazy_pie.db") -> FastAPI:
    engine = init_db(db_path=db_path)
    session_factory = sessionmaker(bind=engine)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Ensure state is set on startup (supplements eager init below)
        app.state.directive_queue = asyncio.Queue()
        async def prune_loop():
            while True:
                await asyncio.sleep(6 * 3600)
                try:
                    prune_agent_events(session_factory)
                except Exception as e:
                    logger.warning(f"prune error: {e}")
        asyncio.create_task(prune_loop())
        yield

    app = FastAPI(title="Lazy Pie API", lifespan=lifespan)

    # Set state eagerly so routes work even when lifespan is not triggered (e.g. tests)
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.directive_queue = asyncio.Queue()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(directives_router)

    @app.exception_handler(Exception)
    async def generic_handler(request: Request, exc: Exception):
        return JSONResponse(status_code=500, content={"error": str(exc)})

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
