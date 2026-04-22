from fastapi import APIRouter, HTTPException
from typing import List
import uuid
from datetime import datetime

from ..models import (
    Project, ProjectCreateRequest, ProjectStatus, ProjectType
)
from ..services.storage import storage_service

router = APIRouter()


@router.post("", response_model=Project)
async def create_project(request: ProjectCreateRequest):
    project_id = str(uuid.uuid4())
    slug = request.title.lower().replace(" ", "-")
    slug = "".join(c for c in slug if c.isalnum() or c == "-")

    project = Project(
        project_id=project_id,
        slug=slug,
        title=request.title,
        type=request.type,
        brief_text=request.brief_text,
        status=ProjectStatus.BRIEFING,
    )

    await storage_service.create_project(project)
    return project


@router.get("", response_model=List[Project])
async def list_projects():
    return await storage_service.list_projects()


@router.get("/{slug}", response_model=Project)
async def get_project(slug: str):
    project = await storage_service.get_project(slug)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.delete("/{slug}")
async def delete_project(slug: str):
    await storage_service.delete_project(slug)
    return {"status": "deleted", "slug": slug}
