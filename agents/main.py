"""Main entry point for the AI Company - Non-interactive version."""
import asyncio
import logging

from agents.c_suite import create_all_c_suite
from agents.ceo import create_ceo_agent
from agents.engineering import create_engineering_team
from agents.operations import create_operations_team, create_product_team
from agents.sales import create_sales_team
from config.settings import settings
from db.schema import init_db
from services.model_router import ModelRouter
from services.notification_service import create_notification_service
from services.obsidian_service import create_obsidian_service
from services.self_learning import create_self_learning
from services.skillshop import create_skillshop

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def bootstrap_agents(session_factory=None):
    logger.info("=" * 50)
    logger.info("Initializing Lazy Pie - AI Company")
    logger.info("=" * 50)

    # Initialize database — use provided session_factory or create new one
    logger.info("[1/7] Database...")
    if session_factory is None:
        engine = init_db()
        from sqlalchemy.orm import sessionmaker as _sm
        session_factory = _sm(bind=engine)
    logger.info("     OK")

    # Initialize model router
    logger.info("[2/7] Model Router...")
    router = ModelRouter(base_url=settings.ollama_base_url)
    logger.info(f"     OK: {settings.ollama_base_url}")

    # Initialize CEO
    logger.info("[3/7] CEO...")
    ceo = await create_ceo_agent(session_factory=session_factory)
    status = await ceo.get_company_status()
    logger.info(f"     OK: {status['departments']} departments")

    # Initialize C-Suite
    logger.info("[4/7] C-Suite...")
    c_suite = await create_all_c_suite(session_factory=session_factory)
    logger.info(f"     OK: {len(c_suite)} agents")

    # Initialize departments
    logger.info("[5/7] Departments...")
    engineering = await create_engineering_team(session_factory=session_factory)
    sales = await create_sales_team(session_factory=session_factory)
    operations = await create_operations_team(session_factory=session_factory)
    product = await create_product_team(session_factory=session_factory)
    logger.info(f"     OK: {len(engineering) + len(sales) + len(operations) + len(product)} agents")

    # Initialize services
    logger.info("[6/7] Services...")
    skillshop = await create_skillshop()
    self_learning = await create_self_learning(session_factory=session_factory)
    notification = await create_notification_service(session_factory=session_factory)
    logger.info("     OK")

    # Initialize Obsidian
    logger.info("[7/7] Obsidian...")
    obsidian_path = settings.get_obsidian_path()
    obsidian = None
    if obsidian_path:
        obsidian = await create_obsidian_service(str(obsidian_path))
        logger.info(f"     OK: {obsidian_path}")
    else:
        logger.info("     SKIP: Not configured")

    # Total
    total = 1 + len(c_suite) + len(engineering) + len(sales) + len(operations) + len(product)

    logger.info("=" * 50)
    logger.info(f"AI Company Running — {total} agents")
    logger.info("=" * 50)

    return {
        "ceo": ceo,
        "c_suite": c_suite,
        "engineering": engineering,
        "sales": sales,
        "operations": operations,
        "product": product,
        "router": router,
        "skillshop": skillshop,
        "self_learning": self_learning,
        "notification": notification,
        "obsidian": obsidian,
        "session_factory": session_factory,
    }


if __name__ == "__main__":
    async def _smoke():
        agents = await bootstrap_agents()
        from agents.base import Priority, Task
        task = Task(id=1, title="smoke test directive", description="Build the company", priority=Priority.HIGH)
        result = await agents["ceo"].execute_task(task)
        logger.info(f"Smoke test result: {result.output}")
    asyncio.run(_smoke())
