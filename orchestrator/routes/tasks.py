from fastapi import APIRouter, HTTPException
from typing import List
import uuid
from datetime import datetime

from ..models import Task, TaskType, ModelKey, TaskStatus
from ..services.storage import storage_service

router = APIRouter()

ROUTING_TABLE = {
    "prd": "phi4mini",
    "code_write": "qwen3",
    "code_review": "qwen3",
    "qa": "phi4mini",
    "devops": "phi4mini",
    "marketing": "smollm3",
    "reasoning": "phi4mini",  # Local only
    "fallback": "smollm3",
}


@router.get("", response_model=List[Task])
async def list_tasks(project_id: str = None):
    if project_id:
        tasks = await storage_service.get_tasks(project_id)
    else:
        tasks = await storage_service.list_all_tasks()
    return tasks


@router.get("/{task_id}", response_model=Task)
async def get_task(task_id: str):
    tasks = await storage_service.list_all_tasks()
    for task in tasks:
        if task.task_id == task_id:
            return task
    raise HTTPException(status_code=404, detail="Task not found")


@router.post("")
async def create_task(
    task_type: str,
    project_id: str,
    input: str
):
    if task_type not in ROUTING_TABLE:
        raise HTTPException(status_code=400, detail="Invalid task type")

    task = Task(
        task_id=str(uuid.uuid4()),
        task_type=TaskType(task_type),
        model_key=ModelKey(ROUTING_TABLE[task_type]),
        project_id=project_id,
        input=input,
        status=TaskStatus.QUEUED,
        created_at=datetime.utcnow(),
    )

    await storage_service.create_task(task)
    return task


@router.post("/{task_id}/complete")
async def complete_task(task_id: str, output: str):
    tasks = await storage_service.list_all_tasks()
    for task in tasks:
        if task.task_id == task_id:
            task.output = output
            task.status = TaskStatus.COMPLETE
            task.completed_at = datetime.utcnow()
            await storage_service.update_task(task)
            return task
    raise HTTPException(status_code=404, detail="Task not found")
