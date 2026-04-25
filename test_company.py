import asyncio
from agents.ceo import create_ceo_agent
from agents.c_suite import create_all_c_suite
from agents.engineering import create_engineering_team
from services.model_router import ModelRouter


async def main():
    print("Testing AI Company...")
    
    # Test CEO
    ceo = await create_ceo_agent()
    status = await ceo.get_company_status()
    print(f"  CEO: {status['departments']} departments")
    
    # Test C-Suite
    c_suite = await create_all_c_suite()
    print(f"  C-Suite: {len(c_suite)} agents")
    
    # Test Engineering
    engineering = await create_engineering_team()
    print(f"  Engineering: {len(engineering)} agents")
    
    # Test Model Router
    router = ModelRouter()
    model = router.select_model("Build API")
    print(f"  Model Router: {model.name}")
    
    print("\n=== All tests passed! ===")


if __name__ == "__main__":
    asyncio.run(main())