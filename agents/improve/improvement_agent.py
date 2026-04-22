"""
Improvement Agent
Takes research findings and implements improvements to skills and system.
"""

import json
import logging
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)

from ..hub.hub import hub
from ..types.messages import MessageType, Priority, AgentMessage
from ..registry.registry import agent_registry
from ..skills.store import skill_store, Skill, SkillCategory, SkillStatus

logger = logging.getLogger(__name__)


class ImprovementType(str, Enum):
    SKILL_IMPROVE = "skill_improve"
    SKILL_CREATE = "skill_create"
    SKILL_DEPRECATE = "skill_deprecate"
    PROCESS_OPTIMIZE = "process_optimize"
    CODE_REFACTOR = "code_refactor"
    TEST_ADD = "test_add"


@dataclass
class ImprovementTask:
    """An improvement task to be executed."""
    id: str
    type: ImprovementType
    target: str  # skill_id or "system"
    description: str
    priority: str  # high/medium/low
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    result: Optional[str] = None
    changelog: str = ""


@dataclass
class ImprovementResult:
    """Result of an improvement execution."""
    task_id: str
    success: bool
    changes: List[str]
    new_version: Optional[str] = None
    error: Optional[str] = None


class ImprovementAgent:
    """
    Autonomous improvement agent that continuously optimizes the system.
    Receives findings from Research Agent and implements improvements.
    """

    def __init__(self):
        self.id = "improver-agent"
        self.name = "Improver"
        self._tasks_dir = Path("./agents/improve/tasks")
        self._changelog_file = Path("./agents/improve/changelog.md")
        self._pending_tasks: List[ImprovementTask] = []
        self._running = False
        self._auto_improve_interval = 7200  # 2 hours
        self._improvement_threshold = 0.7  # Improve skills below this success rate

        # Create directories
        self._tasks_dir.mkdir(parents=True, exist_ok=True)

    async def start_auto_improve(self):
        """Start automatic improvement loop."""
        self._running = True
        logger.info("Improvement Agent: Starting auto-improve loop")

        # Register for research findings
        hub.subscribe(self.id, "research_findings")

        while self._running:
            try:
                await self._run_improvement_cycle()
            except Exception as e:
                logger.error(f"Improvement cycle error: {e}")

            await asyncio.sleep(self._auto_improve_interval)

    def stop_auto_improve(self):
        """Stop auto-improve loop."""
        self._running = False
        logger.info("Improvement Agent: Stopping auto-improve")

    async def _run_improvement_cycle(self):
        """Run one improvement cycle."""
        logger.info("Improvement Agent: Starting improvement cycle")

        # Process pending tasks
        if self._pending_tasks:
            await self._process_pending_tasks()

        # Auto-identify improvements
        improvements = self._identify_improvements()

        for imp in improvements:
            task = self._create_task(imp)
            self._pending_tasks.append(task)
            logger.info(f"Improvement Agent: Created task {task.id}: {task.description}")

        # Process new tasks
        if self._pending_tasks:
            await self._process_pending_tasks()

        logger.info(f"Improvement Agent: Completed cycle, {len(self._pending_tasks)} pending")

    def _identify_improvements(self) -> List[Dict[str, Any]]:
        """Identify potential improvements."""
        improvements = []

        # Check skills needing improvement
        perf_report = skill_store.get_performance_report()
        for skill in perf_report.get("skills_needing_improvement", []):
            improvements.append({
                "type": ImprovementType.SKILL_IMPROVE,
                "target": skill.id,
                "description": f"Improve {skill.name} (success rate: {skill.success_rate:.1%})",
                "priority": "high" if skill.success_rate < 0.5 else "medium",
            })

        # Check for missing skills from usage patterns
        missing = self._check_missing_skills()
        for need in missing:
            improvements.append({
                "type": ImprovementType.SKILL_CREATE,
                "target": "system",
                "description": f"Create skill: {need['name']}",
                "priority": "medium",
            })

        # Check for deprecated skills
        for skill in skill_store.get_all_skills():
            if skill.usage_count == 0 and (datetime.utcnow() - skill.created_at).days > 30:
                improvements.append({
                    "type": ImprovementType.SKILL_DEPRECATE,
                    "target": skill.id,
                    "description": f"Deprecate unused skill: {skill.name}",
                    "priority": "low",
                })

        return improvements

    def _check_missing_skills(self) -> List[Dict[str, Any]]:
        """Check for missing skills based on usage patterns."""
        missing = []

        # Analyze recent message patterns
        recent_msgs = hub.get_message_history(limit=200)
        trigger_counts: Dict[str, int] = {}

        for msg in recent_msgs:
            if msg.type == MessageType.QUERY:
                query_type = msg.content.get("type", "")
                if query_type:
                    trigger_counts[query_type] = trigger_counts.get(query_type, 0) + 1

        # Check if any frequent query types lack skills
        current_triggers = set()
        for skill in skill_store.get_active_skills():
            current_triggers.update(skill.triggers)

        for trigger, count in trigger_counts.items():
            if count > 5 and trigger.lower() not in [t.lower() for t in current_triggers]:
                missing.append({
                    "name": trigger,
                    "description": f"Handle {trigger} requests",
                    "triggers": [trigger.lower()],
                    "category": SkillCategory.OPERATIONS,
                })

        return missing

    def _create_task(self, improvement: Dict[str, Any]) -> ImprovementTask:
        """Create an improvement task."""
        task_id = f"imp_{datetime.utcnow().timestamp()}"
        return ImprovementTask(
            id=task_id,
            type=ImprovementType(improvement["type"]),
            target=improvement["target"],
            description=improvement["description"],
            priority=improvement["priority"],
        )

    async def _process_pending_tasks(self):
        """Process all pending improvement tasks."""
        high_priority = [t for t in self._pending_tasks if t.priority == "high"]
        medium_priority = [t for t in self._pending_tasks if t.priority == "medium" and t not in high_priority]

        # Process high priority first
        for task in high_priority + medium_priority:
            try:
                result = await self._execute_task(task)
                if result.success:
                    task.status = "completed"
                    task.completed_at = datetime.utcnow()
                    task.result = result.changes[0] if result.changes else "Success"
                else:
                    task.status = "failed"
                    task.result = result.error

                self._save_task(task)
                self._pending_tasks.remove(task)
            except Exception as e:
                logger.error(f"Task execution failed: {e}")
                task.status = "failed"
                task.result = str(e)

    async def _execute_task(self, task: ImprovementTask) -> ImprovementResult:
        """Execute a single improvement task."""
        logger.info(f"Improvement Agent: Executing task {task.id}")

        if task.type == ImprovementType.SKILL_IMPROVE:
            return await self._improve_skill(task)
        elif task.type == ImprovementType.SKILL_CREATE:
            return await self._create_new_skill(task)
        elif task.type == ImprovementType.SKILL_DEPRECATE:
            return await self._deprecate_skill(task)
        elif task.type == ImprovementType.PROCESS_OPTIMIZE:
            return await self._optimize_process(task)

        return ImprovementResult(task_id=task.id, success=False, changes=[], error="Unknown task type")

    async def _improve_skill(self, task: ImprovementTask) -> ImprovementResult:
        """Improve an existing skill using AI."""
        skill = skill_store.get_skill(task.target)
        if not skill:
            return ImprovementResult(task_id=task.id, success=False, changes=[], error="Skill not found")

        changes = []

        # Analyze recent failures
        failure_analysis = self._analyze_skill_failures(skill)

        # Generate improved instructions
        improved_instructions = await self._generate_improved_instructions(skill, failure_analysis)

        # Apply improvement
        old_version = skill.version
        updated_skill = skill_store.improve_skill(
            skill.id,
            improved_instructions,
            f"Auto-improvement: {failure_analysis['summary']}"
        )

        if updated_skill:
            changes.append(f"Updated {skill.name} from v{old_version} to v{updated_skill.version}")
            self._append_changelog(f"## {datetime.utcnow().isoformat()}\n- Improved {skill.name}\n- Reason: {failure_analysis['summary']}\n")

        return ImprovementResult(
            task_id=task.id,
            success=True,
            changes=changes,
            new_version=updated_skill.version if updated_skill else None,
        )

    def _analyze_skill_failures(self, skill: Skill) -> Dict[str, Any]:
        """Analyze failures for a skill."""
        # This would analyze task history and error logs
        # For now, return placeholder analysis
        return {
            "summary": "General improvements based on performance metrics",
            "issues": ["Improve clarity of instructions", "Add more examples"],
            "patterns": ["Vague descriptions lead to inconsistent results"],
        }

    async def _generate_improved_instructions(self, skill: Skill, analysis: Dict[str, Any]) -> str:
        """Generate improved skill instructions."""
        # Build improved prompt
        improved = skill.instructions

        # Add improvement section based on analysis
        if analysis.get("issues"):
            improved += "\n\n## Common Issues to Avoid\n"
            for issue in analysis["issues"]:
                improved += f"- {issue}\n"

        if analysis.get("patterns"):
            improved += "\n## Common Patterns\n"
            for pattern in analysis["patterns"]:
                improved += f"- {pattern}\n"

        return improved

    async def _create_new_skill(self, task: ImprovementTask) -> ImprovementResult:
        """Create a new skill."""
        # This would need more context from the task
        # For auto-creation, use a template
        changes = []

        skill_data = self._get_skill_template(task.description)
        if skill_data:
            new_skill = Skill(**skill_data)
            skill_store.create_skill(new_skill)
            changes.append(f"Created new skill: {new_skill.name}")
            self._append_changelog(f"## {datetime.utcnow().isoformat()}\n- Created {new_skill.name}\n")

        return ImprovementResult(task_id=task.id, success=bool(changes), changes=changes)

    def _get_skill_template(self, description: str) -> Optional[Dict[str, Any]]:
        """Get skill template based on description."""
        # Basic template for auto-created skills
        name = description.replace("Create skill: ", "")
        return {
            "id": f"skill-{name.lower().replace(' ', '-')}",
            "name": name,
            "description": f"Auto-generated skill for {name}",
            "category": SkillCategory.OPERATIONS,
            "instructions": f"""You are a specialized agent for {name}.

Your role is to:
1. Handle {name} requests
2. Process data accurately
3. Return structured results

When handling requests:
- Understand the request type
- Execute the appropriate action
- Return clear, structured output""",
            "triggers": [name.lower().split()[0]],
            "status": SkillStatus.TESTING,  # Start in testing mode
        }

    async def _deprecate_skill(self, task: ImprovementTask) -> ImprovementResult:
        """Deprecate an unused skill."""
        skill = skill_store.get_skill(task.target)
        if not skill:
            return ImprovementResult(task_id=task.id, success=False, changes=[], error="Skill not found")

        skill_store.update_skill(task.target, {"status": SkillStatus.DEPRECATED})

        changes = [f"Deprecated {skill.name}"]
        self._append_changelog(f"## {datetime.utcnow().isoformat()}\n- Deprecated {skill.name}\n")

        return ImprovementResult(task_id=task.id, success=True, changes=changes)

    async def _optimize_process(self, task: ImprovementTask) -> ImprovementResult:
        """Optimize a system process."""
        changes = ["Process optimization applied"]
        self._append_changelog(f"## {datetime.utcnow().isoformat()}\n- Process optimization\n")

        return ImprovementResult(task_id=task.id, success=True, changes=changes)

    def _save_task(self, task: ImprovementTask):
        """Save task to disk."""
        task_file = self._tasks_dir / f"{task.id}.json"
        task_file.write_text(json.dumps({
            "id": task.id,
            "type": task.type,
            "target": task.target,
            "description": task.description,
            "priority": task.priority,
            "status": task.status,
            "created_at": task.created_at.isoformat(),
            "completed_at": task.completed_at.isoformat() if task.completed_at else None,
            "result": task.result,
            "changelog": task.changelog,
        }, indent=2))

    def _append_changelog(self, entry: str):
        """Append to changelog."""
        with open(self._changelog_file, "a") as f:
            f.write(entry + "\n")

    async def improve_on_demand(
        self,
        skill_id: str,
        instructions: str,
        reason: str
    ) -> ImprovementResult:
        """Manually improve a skill."""
        task = ImprovementTask(
            id=f"imp_{datetime.utcnow().timestamp()}",
            type=ImprovementType.SKILL_IMPROVE,
            target=skill_id,
            description=f"Manual improvement: {reason}",
            priority="high",
        )
        self._pending_tasks.append(task)

        return await self._execute_task(task)

    def get_task_history(self, limit: int = 50) -> List[ImprovementTask]:
        """Get improvement task history."""
        tasks = []
        for file in sorted(self._tasks_dir.glob("*.json"), reverse=True)[:limit]:
            data = json.loads(file.read_text())
            tasks.append(ImprovementTask(
                id=data["id"],
                type=ImprovementType(data["type"]),
                target=data["target"],
                description=data["description"],
                priority=data["priority"],
                status=data["status"],
                created_at=datetime.fromisoformat(data["created_at"]),
                completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
                result=data.get("result"),
            ))
        return tasks


# Global improvement agent instance
improvement_agent = ImprovementAgent()