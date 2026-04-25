import re
from enum import Enum
from typing import Optional
from datetime import datetime, UTC
import logging

logger = logging.getLogger(__name__)


class ProjectPlatform(str, Enum):
    UPWORK = "upwork"
    FREELANCER = "freelancer"


class ProjectStatus(str, Enum):
    DISCOVERED = "discovered"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Project:
    def __init__(
        self,
        title: str,
        platform: str,
        url: str,
        budget: Optional[str] = None,
        description: Optional[str] = None,
        skills_required: Optional[list[str]] = None
    ):
        self.id = id(self)
        self.title = title
        self.platform = platform
        self.url = url
        self.budget = budget
        self.description = description
        self.skills_required = skills_required or []
        self.status = ProjectStatus.DISCOVERED
        self.discovered_at = datetime.now(UTC)
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "platform": self.platform,
            "url": self.url,
            "budget": self.budget,
            "description": self.description,
            "skills_required": self.skills_required,
            "status": self.status.value,
            "discovered_at": self.discovered_at.isoformat()
        }


def _parse_budget_lower(budget_str: str) -> Optional[float]:
    """Return the first numeric value from strings like '$500', '$500-$5000'."""
    nums = re.findall(r'\d+', budget_str.replace(',', ''))
    return float(nums[0]) if nums else None


class DiscoveryAgent:
    def __init__(self):
        self._projects = []
        self._last_scan = None
        self._search_queries = [
            "Python", "React", "JavaScript", "Node.js", "API",
            "web development", "mobile app", "Vue", "Angular",
            "Django", "FastAPI", "SQL", "database"
        ]
    
    async def discover_projects(self, platform: str, max_results: int = 10) -> list[Project]:
        logger.info(f"Scanning {platform} for projects...")
        
        projects = []
        
        for query in self._search_queries[:max_results]:
            project = Project(
                title=f"Build {query} project",
                platform=platform,
                url=f"https://{platform}.com/jobs/{hash(query) % 10000}",
                budget="$500-$5000",
                description=f"Looking for {query} developer",
                skills_required=[query]
            )
            projects.append(project)
        
        self._projects.extend(projects)
        self._last_scan = datetime.now(UTC)
        
        logger.info(f"Discovered {len(projects)} projects from {platform}")
        return projects
    
    async def filter_by_skills(self, skills: list[str]) -> list[Project]:
        filtered = []
        for project in self._projects:
            if any(skill.lower() in [s.lower() for s in project.skills_required] for skill in skills):
                filtered.append(project)
        return filtered
    
    async def filter_by_budget(self, min_budget: Optional[str] = None, max_budget: Optional[str] = None) -> list[Project]:
        min_val = _parse_budget_lower(min_budget) if min_budget else None
        max_val = _parse_budget_lower(max_budget) if max_budget else None
        filtered = []
        for p in self._projects:
            low = _parse_budget_lower(p.budget) if p.budget else None
            if low is None:
                continue
            if min_val is not None and low < min_val:
                continue
            if max_val is not None and low > max_val:
                continue
            filtered.append(p)
        return filtered
    
    def get_relevant_projects(self, relevance_threshold: float = 0.5) -> list[Project]:
        return [p for p in self._projects if p.skills_required]
    
    def get_all_projects(self) -> list[Project]:
        return self._projects.copy()
    
    def get_projects_by_platform(self, platform: str) -> list[Project]:
        return [p for p in self._projects if p.platform == platform]
    
    @property
    def last_scan(self) -> Optional[datetime]:
        return self._last_scan


class MockScraper:
    @staticmethod
    async def scrape_upwork(query: str, max_results: int = 10) -> list[dict]:
        logger.info(f"Scraping Upwork for: {query}")
        
        return [
            {
                "title": f"Build {query} Application",
                "url": f"https://upwork.com/jobs/abc{hash(query + str(i))}",
                "budget": "$1000-5000",
                "description": f"Need experienced {query} developer",
                "skills_required": [query]
            }
            for i in range(max_results)
        ]
    
    @staticmethod
    async def scrape_freelancer(query: str, max_results: int = 10) -> list[dict]:
        logger.info(f"Scraping Freelancer for: {query}")
        
        return [
            {
                "title": f"{query} Project",
                "url": f"https://freelancer.com/projects/{hash(query + str(i))}",
                "budget": "$500-3000",
                "description": f"Need {query} expert",
                "skills_required": [query]
            }
            for i in range(max_results)
        ]


async def create_discovery_agent() -> DiscoveryAgent:
    return DiscoveryAgent()


if __name__ == "__main__":
    import asyncio
    
    async def main():
        agent = await create_discovery_agent()
        
        await agent.discover_projects("upwork", max_results=5)
        
        projects = agent.get_all_projects()
        print(f"Total projects: {len(projects)}")
        
        for p in projects[:3]:
            print(f"  - {p.title} ({p.platform}): {p.budget}")
    
    asyncio.run(main())