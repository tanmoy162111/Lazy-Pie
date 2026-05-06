# services/lead_discovery.py
import asyncio
import hashlib
import logging
from typing import Any

import feedparser
import httpx
from pydantic import BaseModel

from config.settings import settings

log = logging.getLogger(__name__)


class Lead(BaseModel):
    description: str
    title: str | None = None
    url: str | None = None
    platform: str | None = None
    budget: str | None = None
    skills: list[str] = []

    def dedup_hash(self) -> str:
        key = self.url or self.title or self.description[:256]
        return hashlib.sha256(key.encode()).hexdigest()[:32]


RSS_FEEDS: dict[str, str] = {
    "remoteok": "https://remoteok.com/remote-jobs.rss",
    "weworkremotely": "https://weworkremotely.com/categories/remote-programming-jobs.rss",
    "himalayas": "https://himalayas.app/jobs/feed",
    "jobicy": "https://jobicy.com/?feed=job_feed",
}

JSON_FEEDS: dict[str, str] = {
    "remotive": "https://remotive.com/api/remote-jobs",
    "workingnomads": "https://www.workingnomads.com/api/exposed_jobs/?format=json",
}


class RSSFeedAdapter:
    async def fetch(self, platform: str) -> list[Lead]:
        url = RSS_FEEDS.get(platform)
        if url is None:
            return []
        try:
            loop = asyncio.get_running_loop()
            parsed = await loop.run_in_executor(None, feedparser.parse, url)
            leads = []
            for entry in parsed.entries:
                leads.append(Lead(
                    title=entry.get("title"),
                    url=entry.get("link"),
                    description=entry.get("summary", entry.get("title", "")),
                    platform=platform,
                ))
            return leads
        except Exception as exc:
            log.warning("rss_feed_error platform=%s error=%s", platform, exc)
            return []

    async def fetch_all(self) -> list[Lead]:
        active = [p for p in RSS_FEEDS if p in settings.scraper_platforms]
        tasks = [self.fetch(p) for p in active]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        leads: list[Lead] = []
        for r in results:
            if isinstance(r, list):
                leads.extend(r)
            else:
                log.warning("rss_fetch_exception error=%s", r)
        return leads


class JSONFeedAdapter:
    async def fetch(self, platform: str) -> list[Lead]:
        url = JSON_FEEDS.get(platform)
        if url is None:
            return []
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.get(url)
                r.raise_for_status()
                data = r.json()
            jobs: list[dict[str, Any]] = []
            if isinstance(data, list):
                jobs = data
            elif isinstance(data, dict):
                jobs = data.get("jobs", data.get("results", []))
            leads = []
            for job in jobs:
                leads.append(Lead(
                    title=job.get("title"),
                    url=job.get("url") or job.get("link"),
                    description=job.get("description", job.get("title", "")),
                    platform=platform,
                ))
            return leads
        except Exception as exc:
            log.warning("json_feed_error platform=%s error=%s", platform, exc)
            return []

    async def fetch_all(self) -> list[Lead]:
        active = [p for p in JSON_FEEDS if p in settings.scraper_platforms]
        tasks = [self.fetch(p) for p in active]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        leads: list[Lead] = []
        for r in results:
            if isinstance(r, list):
                leads.extend(r)
            else:
                log.warning("json_fetch_exception", error=str(r))
        return leads


class LeadDiscoveryService:
    def __init__(self):
        self._rss = RSSFeedAdapter()
        self._json = JSONFeedAdapter()

    def deduplicate(self, leads: list[Lead]) -> list[Lead]:
        seen: set[str] = set()
        result: list[Lead] = []
        for lead in leads:
            h = lead.dedup_hash()
            if h not in seen:
                seen.add(h)
                result.append(lead)
        return result

    async def run_rss_adapters(self) -> list[Lead]:
        if not settings.scraper_platforms:
            log.warning("no_platforms_enabled")
            return []
        return self.deduplicate(await self._rss.fetch_all())

    async def run_all_adapters(self) -> list[Lead]:
        """Runs RSS + JSON feeds. HTMLScraperAdapter added in Task 9 (#7)."""
        if not settings.scraper_platforms:
            log.warning("no_platforms_enabled")
            return []
        rss_leads = await self._rss.fetch_all()
        json_leads = await self._json.fetch_all()
        return self.deduplicate(rss_leads + json_leads)
