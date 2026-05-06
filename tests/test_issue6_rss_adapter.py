# tests/test_issue6_rss_adapter.py
from unittest.mock import patch

import pytest


RSS_SAMPLE = """<?xml version="1.0"?>
<rss version="2.0">
  <channel>
    <title>Remote Jobs</title>
    <item>
      <title>Senior Python Developer</title>
      <link>https://remoteok.com/jobs/12345</link>
      <description>We need a Python developer with FastAPI experience</description>
    </item>
    <item>
      <title>React Frontend Engineer</title>
      <link>https://remoteok.com/jobs/12346</link>
      <description>Building dashboards with React and TypeScript</description>
    </item>
  </channel>
</rss>"""

JSON_SAMPLE = {
    "jobs": [
        {"title": "ML Engineer", "url": "https://remotive.com/job/111", "description": "Build ML pipelines"},
        {"title": "Django Dev", "url": "https://remotive.com/job/112", "description": "Django REST API"},
    ]
}


async def test_lead_model_requires_description():
    from services.lead_discovery import Lead
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        Lead()   # description missing


async def test_lead_dedup_hash_uses_url_when_available():
    from services.lead_discovery import Lead
    lead = Lead(description="Build something", url="https://example.com/job/1")
    lead2 = Lead(description="Different description", url="https://example.com/job/1")
    assert lead.dedup_hash() == lead2.dedup_hash()   # same URL → same hash


async def test_lead_dedup_hash_falls_back_to_description():
    from services.lead_discovery import Lead
    lead = Lead(description="Build a React dashboard for data visualisation")
    h = lead.dedup_hash()
    assert isinstance(h, str) and len(h) == 32


async def test_rss_adapter_parses_sample_feed():
    from services.lead_discovery import RSSFeedAdapter
    import feedparser

    _real_parse = feedparser.parse  # capture real parse before mock is applied

    def fake_parse(url):
        return _real_parse(RSS_SAMPLE)

    adapter = RSSFeedAdapter()
    with patch("feedparser.parse", side_effect=fake_parse):
        leads = await adapter.fetch("remoteok")

    assert len(leads) == 2
    assert any("Python" in l.title for l in leads)
    assert all(l.url is not None for l in leads)
    assert all(l.platform == "remoteok" for l in leads)


async def test_rss_adapter_skips_malformed_feed():
    from services.lead_discovery import RSSFeedAdapter

    def bad_parse(url):
        raise ConnectionError("network error")

    adapter = RSSFeedAdapter()
    with patch("feedparser.parse", side_effect=bad_parse):
        leads = await adapter.fetch("remoteok")   # should return [] not raise

    assert leads == []


async def test_lead_discovery_service_deduplicates():
    from services.lead_discovery import Lead, LeadDiscoveryService
    service = LeadDiscoveryService()
    leads = [
        Lead(description="Build X", url="https://example.com/1"),
        Lead(description="Build X again", url="https://example.com/1"),   # same URL → dupe
        Lead(description="Build Y", url="https://example.com/2"),
    ]
    deduped = service.deduplicate(leads)
    assert len(deduped) == 2


async def test_service_skips_disabled_platform(monkeypatch):
    from config.settings import settings
    from services.lead_discovery import LeadDiscoveryService
    monkeypatch.setattr(settings, "scraper_platforms", [])
    service = LeadDiscoveryService()
    leads = await service.run_rss_adapters()
    assert leads == []


async def test_json_adapter_parses_jobs_response():
    from services.lead_discovery import JSONFeedAdapter
    import json
    import httpx

    adapter = JSONFeedAdapter()
    json_bytes = json.dumps(JSON_SAMPLE).encode()
    mock_response = httpx.Response(200, content=json_bytes)
    mock_response.request = httpx.Request("GET", "https://remotive.com/api/remote-jobs")

    with patch("httpx.AsyncClient.get", return_value=mock_response):
        leads = await adapter.fetch("remotive")

    assert len(leads) == 2
    assert any("ML" in l.title for l in leads)
    assert all(l.platform == "remotive" for l in leads)


async def test_json_adapter_returns_empty_on_http_error():
    from services.lead_discovery import JSONFeedAdapter
    import httpx

    adapter = JSONFeedAdapter()

    async def bad_get(*args, **kwargs):
        raise httpx.ConnectError("connection refused")

    with patch("httpx.AsyncClient.get", side_effect=bad_get):
        leads = await adapter.fetch("remotive")

    assert leads == []
