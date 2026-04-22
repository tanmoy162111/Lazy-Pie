from fastapi import APIRouter, HTTPException
from typing import List, Dict
from datetime import datetime

from ..models import Checkpoint, CheckpointStatus, ApprovalRequest
from ..services.storage import storage_service

router = APIRouter()


@router.get("")
async def list_checkpoints() -> Dict[str, Checkpoint]:
    projects = await storage_service.list_projects()
    result = {}
    
    for project in projects:
        checkpoints = await storage_service.get_checkpoints(project.slug)
        if checkpoints:
            for key, cp in checkpoints.model_dump().items():
                if cp.get("status") == CheckpointStatus.PENDING:
                    result[f"{project.slug}:{key}"] = Checkpoint(**cp)
    
    return result


@router.post("/{slug}/{checkpoint_type}")
async def respond_approval(
    slug: str,
    checkpoint_type: str,
    request: ApprovalRequest
):
    valid_types = ["brief", "deploy", "marketing"]
    if checkpoint_type not in valid_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid checkpoint. Must be one of: {valid_types}"
        )

    project = await storage_service.get_project(slug)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    checkpoints = await storage_service.get_checkpoints(slug)
    if not checkpoints:
        raise HTTPException(status_code=404, detail="No checkpoints found")

    checkpoint = getattr(checkpoints, checkpoint_type)
    if request.approved:
        checkpoint.status = CheckpointStatus.APPROVED
        checkpoint.approved_at = datetime.utcnow()
    else:
        checkpoint.status = CheckpointStatus.REJECTED
        checkpoint.rejected_reason = request.reason

    await storage_service.update_checkpoints(slug, checkpoints)

    return {
        "status": "updated",
        "checkpoint": checkpoint_type,
        "approved": request.approved,
    }