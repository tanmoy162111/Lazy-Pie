import json
import aiofiles
from pathlib import Path
from typing import List, Optional
import os

from ..config import settings
from ..models import Project, Checkpoints, Task
from .memory import ObsidianService, create_obsidian_service


class StorageService:
    def __init__(self):
        self.base_path = Path(settings.projects_dir)
        self.base_path.mkdir(parents=True, exist_ok=True)

        self.obsidian: Optional[ObsidianService] = None
        if settings.obsidian_vault_path:
            self.obsidian = create_obsidian_service(settings.obsidian_vault_path)

    def _project_path(self, slug: str) -> Path:
        return self.base_path / slug

    async def create_project(self, project: Project):
        path = self._project_path(project.slug)
        path.mkdir(parents=True, exist_ok=True)

        brief_file = path / "brief.json"
        async with aiofiles.open(brief_file, "w") as f:
            await f.write(project.model_dump_json(indent=2))

        tasks_file = path / "tasks.json"
        async with aiofiles.open(tasks_file, "w") as f:
            await f.write("[]")

        checkpoints = Checkpoints()
        checkpoints_file = path / "checkpoints.json"
        async with aiofiles.open(checkpoints_file, "w") as f:
            await f.write(checkpoints.model_dump_json(indent=2))

        (path / "logs").mkdir(exist_ok=True)
        (path / "marketing").mkdir(exist_ok=True)

        if self.obsidian:
            await self.obsidian.save_project_context(
                project.slug,
                {
                    "project": project.model_dump(),
                    "status": "created",
                }
            )

    async def get_project(self, slug: str) -> Optional[Project]:
        brief_file = self._project_path(slug) / "brief.json"
        if not brief_file.exists():
            return None

        async with aiofiles.open(brief_file, "r") as f:
            content = await f.read()
            return Project.model_validate_json(content)

    async def list_projects(self) -> List[Project]:
        projects = []
        for path in self.base_path.iterdir():
            if path.is_dir():
                project = await self.get_project(path.name)
                if project:
                    projects.append(project)
        return projects

    async def delete_project(self, slug: str):
        import shutil
        path = self._project_path(slug)
        if path.exists():
            shutil.rmtree(path)

    async def get_checkpoints(self, slug: str) -> Optional[Checkpoints]:
        checkpoints_file = self._project_path(slug) / "checkpoints.json"
        if not checkpoints_file.exists():
            return None

        async with aiofiles.open(checkpoints_file, "r") as f:
            content = await f.read()
            return Checkpoints.model_validate_json(content)

    async def update_checkpoints(self, slug: str, checkpoints: Checkpoints):
        checkpoints_file = self._project_path(slug) / "checkpoints.json"
        async with aiofiles.open(checkpoints_file, "w") as f:
            await f.write(checkpoints.model_dump_json(indent=2))

    async def create_task(self, task: Task):
        tasks_file = self._project_path(task.project_id) / "tasks.json"
        tasks = await self.get_tasks(task.project_id)
        tasks.append(task)
        async with aiofiles.open(tasks_file, "w") as f:
            await f.write(json.dumps([t.model_dump() for t in tasks], default=str))

    async def get_tasks(self, project_id: str) -> List[Task]:
        tasks_file = self._project_path(project_id) / "tasks.json"
        if not tasks_file.exists():
            return []

        async with aiofiles.open(tasks_file, "r") as f:
            content = await f.read()
            data = json.loads(content)
            return [Task(**t) for t in data]

    async def list_all_tasks(self) -> List[Task]:
        tasks = []
        for path in self.base_path.iterdir():
            if path.is_dir():
                project_tasks = await self.get_tasks(path.name)
                tasks.extend(project_tasks)
        return tasks

    async def update_task(self, task: Task):
        tasks_file = self._project_path(task.project_id) / "tasks.json"
        tasks = await self.get_tasks(task.project_id)
        for i, t in enumerate(tasks):
            if t.task_id == task.task_id:
                tasks[i] = task
                break
        async with aiofiles.open(tasks_file, "w") as f:
            await f.write(json.dumps([t.model_dump() for t in tasks], default=str))


storage_service = StorageService()
