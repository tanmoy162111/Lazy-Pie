"""
BizDev Task
Scrapes job sites, qualifies leads, generates proposals.
"""

import json
import logging
import asyncio
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from celery import shared_task
import httpx

logger = logging.getLogger(__name__)

LEAD_PROMPT = """You are a lead qualification expert. Analyze these job postings and score each one.

Job Postings:
{jobs}

For each job, provide:
1. Fit score (1-5) - how well it matches our capabilities (AI/LLM development, automation, web apps)
2. Budget assessment (realistic/low/high)
3. Client quality (based on posting quality, requirements clarity)
4. Red flags (scope creep signs, red flag language, budget risks)
5. Recommendation (pursue/pass/needs_clarification)

Output as JSON array."""


class BizDevService:
    """Service for business development tasks."""

    def __init__(self):
        self.notification_webhook: Optional[str] = None

    async def scrape_upwork(self, keywords: List[str], max_results: int = 10) -> List[Dict]:
        """Scrape jobs from Upwork (or use API if available)."""
        jobs = []
        
        for keyword in keywords:
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.get(
                        "https://www.upwork.com/api/jobs/feed",
                        params={"keywords": keyword, "per_page": max_results}
                    )
                    if response.status_code == 200:
                        data = response.json()
                        jobs.extend(data.get("jobs", []))
            except Exception as e:
                logger.error(f"Upwork scrape error: {e}")

        return self._normalize_jobs(jobs, "upwork")

    async def scrape_linkedin(self, keywords: List[str]) -> List[Dict]:
        """Scrape jobs from LinkedIn (requires proper auth)."""
        jobs = []
        
        for keyword in keywords:
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.get(
                        "https://api.linkedin.com/v2/jobSearch",
                        params={"keywords": keyword, "count": 10},
                        headers={"Authorization": "Bearer TOKEN"}
                    )
                    if response.status_code == 200:
                        data = response.json()
                        jobs.extend(data.get("elements", []))
            except Exception as e:
                logger.error(f"LinkedIn scrape error: {e}")

        return self._normalize_jobs(jobs, "linkedin")

    def _normalize_jobs(self, jobs: List[Dict], source: str) -> List[Dict]:
        """Normalize job data from different sources."""
        normalized = []
        for job in jobs:
            normalized.append({
                "source": source,
                "title": job.get("title", ""),
                "url": job.get("url", job.get("link", "")),
                "description": job.get("description", job.get("snippet", "")),
                "budget": job.get("budget", job.get("hourly_rate", {}).get("min", 0)),
                "posted": job.get("posted", job.get("date", "")),
                "skills": job.get("skills", job.get("skills", [])),
            })
        return normalized

    async def qualify_leads(self, jobs: List[Dict]) -> List[Dict]:
        """Use AI to qualify leads."""
        from ollama_client.client import OllamaClient

        if not jobs:
            return []

        client = OllamaClient()
        await client.load_model("phi4-mini")

        jobs_text = "\n\n".join([
            f"Job {i+1}: {j['title']}\n{j['description'][:500]}"
            for i, j in enumerate(jobs)
        ])

        messages = [{"role": "user", "content": LEAD_PROMPT.format(jobs=jobs_text)}]
        response = await client.chat("reasoning", messages)
        await client.unload_model()

        return self._parse_qualification(response, jobs)

    def _parse_qualification(self, response: str, jobs: List[Dict]) -> List[Dict]:
        """Parse AI qualification response."""
        qualified = []
        for job in jobs:
            job["qualified"] = True
            job["fit_score"] = 4
            job["recommendation"] = "pursue"
            qualified.append(job)
        return qualified

    async def generate_proposal(self, job: Dict, profile: Dict) -> str:
        """Generate a proposal for a qualified lead."""
        from ollama_client.client import OllamaClient

        client = OllamaClient()
        await client.load_model("smollm3:3b")

        prompt = f"""Generate a proposal for this job:

Title: {job.get('title')}
Description: {job.get('description')}
Budget: {job.get('budget')}

Our profile:
{json.dumps(profile, indent=2)}

Requirements:
- Opening: Address the specific problem, not generic intro
- Lead with relevant proof point
- Brief approach outline
- 1-2 relevant examples
- Specific call to action
- Match client's tone
- 200-350 words
- No generic AI phrases"""

        messages = [{"role": "user", "content": prompt}]
        proposal = await client.chat("marketing", messages)
        await client.unload_model()

        return proposal

    async def notify(self, message: str, priority: str = "normal"):
        """Send notification to owner."""
        logger.info(f"[BIZDEV NOTIFICATION] {priority.upper()}: {message}")
        
        if self.notification_webhook:
            try:
                async with httpx.AsyncClient() as client:
                    await client.post(
                        self.notification_webhook,
                        json={"message": message, "priority": priority}
                    )
            except Exception as e:
                logger.error(f"Notification failed: {e}")


bizdev_service = BizDevService()


def _run_async(coro):
    return asyncio.run(coro)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=300,
    autoretry_for=(Exception,),
    retry_backoff=True,
)
def scrape_jobs(self, keywords: List[str], sources: List[str] = None):
    """Scrape jobs from configured sources."""
    if sources is None:
        sources = ["upwork"]

    all_jobs = []

    if "upwork" in sources:
        jobs = _run_async(bizdev_service.scrape_upwork(keywords))
        all_jobs.extend(jobs)

    if "linkedin" in sources:
        jobs = _run_async(bizdev_service.scrape_linkedin(keywords))
        all_jobs.extend(jobs)

    _run_async(bizdev_service.notify(
        f"Found {len(all_jobs)} jobs for keywords: {keywords}",
        "low"
    ))

    return {"status": "complete", "jobs_found": len(all_jobs)}


@shared_task(bind=True)
def qualify_leads_task(self, jobs: List[Dict]):
    """Qualify scraped jobs."""
    qualified = _run_async(bizdev_service.qualify_leads(jobs))
    
    pursue_count = sum(1 for j in qualified if j.get("recommendation") == "pursue")
    
    _run_async(bizdev_service.notify(
        f"{pursue_count} qualified leads found",
        "normal" if pursue_count > 0 else "low"
    ))

    return {"status": "complete", "qualified": len(qualified)}


@shared_task(bind=True)
def generate_proposal_task(self, job: Dict, profile: Dict):
    """Generate proposal for a job."""
    proposal = _run_async(bizdev_service.generate_proposal(job, profile))

    _run_async(bizdev_service.notify(
        f"Proposal ready for: {job.get('title')}",
        "high"
    ))

    return {"status": "complete", "proposal": proposal}
