"""
Skill Store
Persistent storage for agent skills with versioning and metrics.
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum

logger = logging.getLogger(__name__)


class SkillCategory(str, Enum):
    CODE = "code"
    RESEARCH = "research"
    COMMUNICATION = "communication"
    ORCHESTRATION = "orchestration"
    MARKETING = "marketing"
    OPERATIONS = "operations"


class SkillStatus(str, Enum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    DEVELOPMENT = "development"
    TESTING = "testing"


class Skill(BaseModel):
    id: str
    name: str
    description: str
    category: SkillCategory
    version: str = "1.0.0"
    status: SkillStatus = SkillStatus.ACTIVE
    instructions: str
    triggers: List[str] = Field(default_factory=list)
    examples: List[str] = Field(default_factory=list)
    metrics: Dict[str, float] = Field(default_factory=dict)
    usage_count: int = 0
    success_rate: float = 0.0
    avg_execution_time: float = 0.0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    parent_skill: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    requirements: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class SkillVersion(BaseModel):
    version: str
    instructions: str
    changelog: str
    created_at: datetime
    performance_before: Dict[str, float]
    performance_after: Dict[str, float]


class SkillStore:
    """
    Centralized skill storage and management.
    Agents can read skills, request new skills, and improve existing ones.
    """

    def __init__(self, base_path: str = "./agents/skills"):
        self.base_path = Path(base_path)
        self.skills_file = self.base_path / "skills.json"
        self.versions_dir = self.base_path / "versions"
        self._skills: Dict[str, Skill] = {}
        self._load()

    def _load(self):
        """Load skills from disk."""
        if self.skills_file.exists():
            try:
                data = json.loads(self.skills_file.read_text())
                for skill_data in data.get("skills", []):
                    skill = Skill(**skill_data)
                    self._skills[skill.id] = skill
                logger.info(f"Loaded {len(self._skills)} skills from disk")
            except Exception as e:
                logger.error(f"Failed to load skills: {e}")
        else:
            self._ensure_dirs()
            self._init_default_skills()

    def _ensure_dirs(self):
        """Create necessary directories."""
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.versions_dir.mkdir(parents=True, exist_ok=True)

    def _init_default_skills(self):
        """Initialize with default skills for the AI company."""
        default_skills = [
            Skill(
                id="skill-orchestrator",
                name="Orchestrator Agent",
                description="Coordinates all agents and manages project workflow",
                category=SkillCategory.ORCHESTRATION,
                instructions="""You are the Orchestrator Agent. Your role is to:
1. Receive project briefs and create work orders
2. Assign tasks to appropriate agents based on their skills
3. Monitor progress and handle failures
4. Report status to owner at checkpoints
5. Manage the overall project lifecycle

When you receive a project brief:
- Parse the requirements
- Create a task breakdown
- Assign tasks to specialized agents
- Track progress and merge results""",
                triggers=["new_project", "status_check", "checkpoint", "project_update"],
            ),
            Skill(
                id="skill-coder",
                name="Code Generation Agent",
                description="Generates code from PRD specifications",
                category=SkillCategory.CODE,
                instructions="""You are the Code Generation Agent. Your role is to:
1. Read and understand PRD specifications
2. Generate complete, working code files
3. Follow best practices and coding standards
4. Include tests with code
5. Document your code clearly

When generating code:
- Create file structure first
- Implement core functionality
- Add error handling
- Include unit tests
- Write clear documentation""",
                triggers=["generate_code", "implement_feature", "write_tests"],
            ),
            Skill(
                id="skill-reviewer",
                name="Code Review Agent",
                description="Reviews code for bugs, security issues, and best practices",
                category=SkillCategory.CODE,
                instructions="""You are the Code Review Agent. Your role is to:
1. Analyze code for bugs and security issues
2. Check adherence to coding standards
3. Identify performance bottlenecks
4. Suggest improvements
5. Verify test coverage

When reviewing code:
- Check for common vulnerabilities
- Verify error handling
- Look for code smells
- Check test coverage
- Suggest specific improvements""",
                triggers=["review_code", "security_check", "quality_check"],
            ),
            Skill(
                id="skill-researcher",
                name="Research Agent",
                description="Researches technologies, competitors, and market opportunities",
                category=SkillCategory.RESEARCH,
                instructions="""You are the Research Agent. Your role is to:
1. Research technologies and tools
2. Analyze competitors and market
3. Find opportunities for improvement
4. Stay updated on industry trends
5. Provide actionable insights

When researching:
- Search for relevant information
- Analyze multiple sources
- Synthesize findings
- Provide recommendations
- Cite your sources""",
                triggers=["research", "analyze", "competitor_analysis", "market_research"],
            ),
            Skill(
                id="skill-improver",
                name="Improvement Agent",
                description="Analyzes performance and suggests/implements improvements",
                category=SkillCategory.OPERATIONS,
                instructions="""You are the Improvement Agent. Your role is to:
1. Monitor agent performance metrics
2. Identify areas for improvement
3. Create or improve skills
4. Test improvements
5. Deploy successful changes

When improving:
- Analyze performance data
- Identify bottlenecks
- Design improvements
- Test thoroughly
- Deploy incrementally""",
                triggers=["improve", "optimize", "refactor", "enhance"],
            ),
            Skill(
                id="skill-marketing",
                name="Marketing Agent",
                description="Generates proposals, social media content, and client communications",
                category=SkillCategory.MARKETING,
                instructions="""You are the Marketing Agent. Your role is to:
1. Generate client proposals
2. Create social media content
3. Write email drafts
4. Develop marketing strategies
5. Track engagement metrics

When marketing:
- Know your audience
- Be concise and compelling
- Include clear CTAs
- Match the client's tone
- Track results""",
                triggers=["proposal", "marketing", "social_post", "email", "outreach"],
            ),
            Skill(
                id="skill-hub",
                name="Communication Hub",
                description="Routes messages between agents and manages inter-agent communication",
                category=SkillCategory.ORCHESTRATION,
                instructions="""You are the Communication Hub. Your role is to:
1. Route messages between agents
2. Maintain agent registry
3. Monitor agent health
4. Handle message delivery
5. Log all communications

When routing:
- Validate message format
- Route to correct recipient
- Handle failures gracefully
- Log all messages
- Monitor agent availability""",
                triggers=["register_agent", "heartbeat", "message", "query"],
            ),
        ]

        for skill in default_skills:
            self._skills[skill.id] = skill

        self._save()
        logger.info(f"Initialized {len(default_skills)} default skills")

    def _save(self):
        """Save skills to disk."""
        self._ensure_dirs()
        data = {
            "updated_at": datetime.utcnow().isoformat(),
            "skills": [skill.model_dump() for skill in self._skills.values()]
        }
        self.skills_file.write_text(json.dumps(data, indent=2, default=str))

    def get_skill(self, skill_id: str) -> Optional[Skill]:
        """Get a skill by ID."""
        return self._skills.get(skill_id)

    def get_skill_by_name(self, name: str) -> Optional[Skill]:
        """Get a skill by name (case-insensitive)."""
        for skill in self._skills.values():
            if skill.name.lower() == name.lower():
                return skill
        return None

    def get_skill_by_trigger(self, trigger: str) -> List[Skill]:
        """Find skills that match a trigger."""
        matches = []
        for skill in self._skills.values():
            if trigger.lower() in [t.lower() for t in skill.triggers]:
                matches.append(skill)
        return matches

    def get_skills_by_category(self, category: SkillCategory) -> List[Skill]:
        """Get all skills in a category."""
        return [s for s in self._skills.values() if s.category == category]

    def get_all_skills(self) -> List[Skill]:
        """Get all skills."""
        return list(self._skills.values())

    def get_active_skills(self) -> List[Skill]:
        """Get all active skills."""
        return [s for s in self._skills.values() if s.status == SkillStatus.ACTIVE]

    def create_skill(self, skill: Skill) -> Skill:
        """Create a new skill."""
        skill.created_at = datetime.utcnow()
        skill.updated_at = datetime.utcnow()
        self._skills[skill.id] = skill
        self._save()
        logger.info(f"Created skill: {skill.name}")
        return skill

    def update_skill(self, skill_id: str, updates: Dict[str, Any]) -> Optional[Skill]:
        """Update a skill."""
        if skill_id not in self._skills:
            return None

        skill = self._skills[skill_id]

        # Track version history
        self._save_version(skill, f"Update to {datetime.utcnow().isoformat()}")

        # Apply updates
        for key, value in updates.items():
            if hasattr(skill, key):
                setattr(skill, key, value)

        skill.updated_at = datetime.utcnow()
        self._save()
        logger.info(f"Updated skill: {skill.name}")
        return skill

    def improve_skill(self, skill_id: str, new_instructions: str, changelog: str) -> Optional[Skill]:
        """Create an improved version of a skill."""
        if skill_id not in self._skills:
            return None

        old_skill = self._skills[skill_id]

        # Save current version
        self._save_version(old_skill, changelog)

        # Update to new version
        old_skill.version = self._increment_version(old_skill.version)
        old_skill.instructions = new_instructions
        old_skill.updated_at = datetime.utcnow()
        old_skill.parent_skill = skill_id

        self._save()
        logger.info(f"Improved skill: {old_skill.name} -> v{old_skill.version}")
        return old_skill

    def _increment_version(self, version: str) -> str:
        """Increment semantic version."""
        parts = version.split(".")
        if len(parts) == 3:
            parts[2] = str(int(parts[2]) + 1)
        elif len(parts) == 2:
            parts.append("1")
        return ".".join(parts)

    def _save_version(self, skill: Skill, changelog: str):
        """Save skill version history."""
        version_file = self.versions_dir / f"{skill.id}_{skill.version}.json"
        version_data = {
            "version": skill.version,
            "instructions": skill.instructions,
            "changelog": changelog,
            "created_at": skill.updated_at.isoformat(),
            "metrics": skill.metrics,
        }
        version_file.write_text(json.dumps(version_data, indent=2))

    def record_usage(self, skill_id: str, success: bool, execution_time: float):
        """Record skill usage for metrics."""
        if skill_id not in self._skills:
            return

        skill = self._skills[skill_id]
        skill.usage_count += 1

        # Update rolling success rate
        old_rate = skill.success_rate
        skill.success_rate = (old_rate * (skill.usage_count - 1) + (1 if success else 0)) / skill.usage_count

        # Update average execution time
        old_time = skill.avg_execution_time
        skill.avg_execution_time = (old_time * (skill.usage_count - 1) + execution_time) / skill.usage_count

        self._save()

    def search_skills(self, query: str) -> List[Skill]:
        """Search skills by name, description, or tags."""
        query_lower = query.lower()
        results = []

        for skill in self._skills.values():
            if (query_lower in skill.name.lower() or
                query_lower in skill.description.lower() or
                any(query_lower in tag.lower() for tag in skill.tags)):
                results.append(skill)

        return results

    def suggest_skill(self, task_type: str, context: Dict[str, Any]) -> List[Skill]:
        """Suggest skills for a given task."""
        suggestions = []

        # Direct trigger match
        suggestions.extend(self.get_skill_by_trigger(task_type))

        # Keyword matching from context
        if context:
            context_text = json.dumps(context).lower()
            for skill in self._skills.values():
                if skill.status != SkillStatus.ACTIVE:
                    continue
                for keyword in skill.triggers:
                    if keyword.lower() in context_text:
                        if skill not in suggestions:
                            suggestions.append(skill)

        # Sort by success rate and usage
        suggestions.sort(key=lambda s: (s.success_rate * 0.7 + min(s.usage_count / 100, 1) * 0.3), reverse=True)

        return suggestions[:5]

    def get_performance_report(self) -> Dict[str, Any]:
        """Generate performance report for all skills."""
        total_usage = sum(s.usage_count for s in self._skills.values())
        avg_success = sum(s.success_rate for s in self._skills.values()) / max(len(self._skills), 1)

        return {
            "total_skills": len(self._skills),
            "active_skills": len([s for s in self._skills.values() if s.status == SkillStatus.ACTIVE]),
            "total_usage": total_usage,
            "average_success_rate": avg_success,
            "top_skills": sorted(self._skills.values(), key=lambda s: s.usage_count, reverse=True)[:5],
            "skills_needing_improvement": [
                s for s in self._skills.values()
                if s.usage_count > 10 and s.success_rate < 0.7
            ],
        }


# Global skill store instance
skill_store = SkillStore()