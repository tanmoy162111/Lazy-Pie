"""
BizDev Routes
Lead scraping, qualification, and proposal management.
"""

from fastapi import APIRouter, HTTPException
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

router = APIRouter()


class JobSearchRequest(BaseModel):
    keywords: List[str]
    sources: Optional[List[str]] = None
    max_results: int = 10


class ProposalRequest(BaseModel):
    job_title: str
    job_description: str
    job_url: str
    budget: Optional[str] = None


class Lead(BaseModel):
    id: str
    source: str
    title: str
    url: str
    description: str
    budget: Optional[str] = None
    fit_score: int = 0
    recommendation: str = "pending"
    scraped_at: datetime


class Proposal(BaseModel):
    id: str
    lead_id: str
    content: str
    status: str = "draft"
    created_at: datetime
    approved: bool = False


LEADS_DB: List[Lead] = []
PROPOSALS_DB: List[Proposal] = []


@router.post("/search")
async def search_jobs(request: JobSearchRequest):
    """Scrape jobs from configured sources."""
    from worker.tasks.bizdev_task import scrape_jobs

    result = scrape_jobs.delay(request.keywords, request.sources)

    return {
        "status": "started",
        "task_id": result.id,
        "message": f"Scraping jobs for: {request.keywords}"
    }


@router.get("/leads", response_model=List[Lead])
async def list_leads():
    """List all scraped leads."""
    return LEADS_DB


@router.post("/qualify")
async def qualify_leads(lead_ids: List[str]):
    """Qualify selected leads."""
    from worker.tasks.bizdev_task import qualify_leads_task

    leads_to_qualify = [l for l in LEADS_DB if l.id in lead_ids]
    jobs = [{
        "title": l.title,
        "description": l.description,
        "url": l.url,
        "budget": l.budget
    } for l in leads_to_qualify]

    result = qualify_leads_task.delay(jobs)

    return {
        "status": "started",
        "task_id": result.id,
        "leads_qualifying": len(leads_to_qualify)
    }


@router.post("/proposal", response_model=Proposal)
async def create_proposal(request: ProposalRequest):
    """Generate a proposal for a lead."""
    from worker.tasks.bizdev_task import generate_proposal_task
    import uuid

    profile = {
        "name": "Solo AI Company",
        "specialties": ["AI Agents", "LLM Development", "Automation", "Web Apps"],
        "hourly_rate": 75
    }

    job = {
        "title": request.job_title,
        "description": request.job_description,
        "url": request.job_url,
        "budget": request.budget
    }

    result = generate_proposal_task.delay(job, profile)
    proposal_id = str(uuid.uuid4())

    proposal = Proposal(
        id=proposal_id,
        lead_id=request.job_url,
        content="Generating...",
        created_at=datetime.utcnow()
    )

    PROPOSALS_DB.append(proposal)

    return {
        **proposal.model_dump(),
        "task_id": result.id
    }


@router.get("/proposals", response_model=List[Proposal])
async def list_proposals():
    """List all proposals."""
    return PROPOSALS_DB


@router.post("/proposal/{proposal_id}/approve")
async def approve_proposal(proposal_id: str):
    """Approve a proposal for submission."""
    for p in PROPOSALS_DB:
        if p.id == proposal_id:
            p.approved = True
            p.status = "approved"
            return {"status": "approved", "proposal_id": proposal_id}

    raise HTTPException(status_code=404, detail="Proposal not found")


@router.post("/notify")
async def test_notification(message: str, priority: str = "normal"):
    """Test notification system."""
    from worker.tasks.bizdev_task import bizdev_service

    await bizdev_service.notify(message, priority)
    return {"status": "sent", "message": message}
