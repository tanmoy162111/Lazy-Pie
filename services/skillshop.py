from enum import Enum
from typing import Optional
from datetime import datetime, UTC
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


class SkillCategory(str, Enum):
    TECHNICAL = "technical"
    BUSINESS = "business"
    OPERATIONS = "operations"
    CREATIVE = "creative"


class Skill(BaseModel):
    id: int
    name: str
    description: str
    category: SkillCategory
    skills_required: list[str] = Field(default_factory=list)
    installed_by: Optional[str] = None
    installed_at: Optional[datetime] = None
    status: str = "available"
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "skills_required": self.skills_required,
            "installed_by": self.installed_by,
            "status": self.status
        }


class Skillshop:
    def __init__(self):
        self._skills = []
        self._skill_count = 0
        self._load_default_skills()
    
    def _load_default_skills(self):
        default_skills = [
            Skill(
                id=1,
                name="web_development",
                description="Build websites and web applications",
                category=SkillCategory.TECHNICAL,
                skills_required=["HTML", "CSS", "JavaScript", "React"]
            ),
            Skill(
                id=2,
                name="api_development",
                description="Build REST and GraphQL APIs",
                category=SkillCategory.TECHNICAL,
                skills_required=["Node.js", "Python", "REST", "GraphQL"]
            ),
            Skill(
                id=3,
                name="mobile_development",
                description="Build iOS and Android apps",
                category=SkillCategory.TECHNICAL,
                skills_required=["React Native", "Swift", "Kotlin"]
            ),
            Skill(
                id=4,
                name="data_analysis",
                description="Analyze data and generate insights",
                category=SkillCategory.TECHNICAL,
                skills_required=["Python", "SQL", "Pandas"]
            ),
            Skill(
                id=5,
                name="project_management",
                description="Manage projects and teams",
                category=SkillCategory.BUSINESS,
                skills_required=["Agile", "Scrum", "Jira"]
            ),
            Skill(
                id=6,
                name="content_writing",
                description="Write marketing content",
                category=SkillCategory.CREATIVE,
                skills_required=["Copywriting", "SEO"]
            ),
        ]
        self._skills.extend(default_skills)
        self._skill_count = len(default_skills)
    
    async def add_skill(
        self,
        name: str,
        description: str,
        category: SkillCategory,
        skills_required: list[str]
    ) -> Skill:
        self._skill_count += 1
        
        skill = Skill(
            id=self._skill_count,
            name=name,
            description=description,
            category=category,
            skills_required=skills_required
        )
        
        self._skills.append(skill)
        logger.info(f"Added skill: {name}")
        return skill
    
    async def install_skill(self, skill_id: int, agent_id: str) -> Optional[Skill]:
        for skill in self._skills:
            if skill.id == skill_id:
                skill.installed_by = agent_id
                skill.installed_at = datetime.now(UTC)
                skill.status = "installed"
                logger.info(f"Skill {skill.name} installed by {agent_id}")
                return skill
        return None
    
    async def request_skill(
        self,
        skill_name: str,
        agent_id: str,
        justification: str
    ) -> dict:
        logger.info(f"Agent {agent_id} requested skill: {skill_name}")
        
        return {
            "skill_name": skill_name,
            "agent_id": agent_id,
            "justification": justification,
            "status": "pending_approval",
            "requested_at": datetime.now(UTC).isoformat()
        }
    
    def get_skills_by_category(self, category: SkillCategory) -> list[Skill]:
        return [s for s in self._skills if s.category == category]
    
    def get_installed_skills(self, agent_id: str) -> list[Skill]:
        return [s for s in self._skills if s.installed_by == agent_id]
    
    def get_available_skills(self) -> list[Skill]:
        return [s for s in self._skills if s.status == "available"]
    
    def get_all_skills(self) -> list[Skill]:
        return self._skills.copy()
    
    def search_skills(self, query: str) -> list[Skill]:
        query_lower = query.lower()
        return [
            s for s in self._skills
            if query_lower in s.name.lower() or query_lower in s.description.lower()
        ]


async def create_skillshop() -> Skillshop:
    return Skillshop()


if __name__ == "__main__":
    import asyncio
    
    async def main():
        shop = await create_skillshop()
        
        print(f"Total skills: {len(shop.get_all_skills())}")
        print(f"Available: {len(shop.get_available_skills())}")
        
        result = await shop.request_skill("new_skill", "agent.1", "Need to handle new tasks")
        print(f"Request: {result}")
    
    asyncio.run(main())