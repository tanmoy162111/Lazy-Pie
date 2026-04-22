"""
Research Agent
Autonomously researches technologies, markets, and opportunities.
Identifies areas for improvement and generates research reports.
"""

import json
import logging
import asyncio
import httpx
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)

from ..hub.hub import hub
from ..types.messages import MessageType, Priority, AgentMessage
from ..registry.registry import agent_registry
from ..skills.store import skill_store, Skill

logger = logging.getLogger(__name__)


class ResearchType(str, Enum):
    TECHNOLOGY = "technology"
    MARKET = "market"
    COMPETITOR = "competitor"
    SKILL_GAP = "skill_gap"
    PERFORMANCE = "performance"
    OPPORTUNITY = "opportunity"


@dataclass
class ResearchFinding:
    """A research finding with supporting evidence."""
    title: str
    summary: str
    source: str
    relevance: float  # 0-1
    impact: str  # high/medium/low
    recommendations: List[str]
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ResearchReport:
    """Complete research report."""
    id: str
    type: ResearchType
    topic: str
    findings: List[ResearchFinding]
    summary: str
    recommendations: List[str]
    created_at: datetime = field(default_factory=datetime.utcnow)
    agent_id: str = "research-agent"


class ResearchAgent:
    """
    Autonomous research agent that continuously improves the system.
    """

    def __init__(self):
        self.id = "research-agent"
        self.name = "Researcher"
        self._research_dir = Path("./agents/research/reports")
        self._research_dir.mkdir(parents=True, exist_ok=True)
        self._findings_cache: Dict[str, List[ResearchFinding]] = {}
        self._running = False
        self._auto_research_interval = 3600  # 1 hour

    async def start_auto_research(self):
        """Start automatic research loop."""
        self._running = True
        logger.info("Research Agent: Starting auto-research loop")

        while self._running:
            try:
                await self._run_research_cycle()
            except Exception as e:
                logger.error(f"Research cycle error: {e}")

            await asyncio.sleep(self._auto_research_interval)

    def stop_auto_research(self):
        """Stop auto-research loop."""
        self._running = False
        logger.info("Research Agent: Stopping auto-research")

    async def _run_research_cycle(self):
        """Run one research cycle."""
        logger.info("Research Agent: Starting research cycle")

        # Research areas to investigate
        research_tasks = [
            self._research_skill_gaps(),
            self._research_performance_improvements(),
            self._research_market_opportunities(),
        ]

        results = await asyncio.gather(*research_tasks, return_exceptions=True)

        # Aggregate findings
        all_findings = []
        for result in results:
            if isinstance(result, list):
                all_findings.extend(result)

        # Share findings with improvement agent
        if all_findings:
            await self._share_findings(all_findings)

        logger.info(f"Research Agent: Found {len(all_findings)} insights")

    async def _research_skill_gaps(self) -> List[ResearchFinding]:
        """Research skill gaps in the current system."""
        findings = []

        # Analyze skill performance
        performance_report = skill_store.get_performance_report()
        needs_improvement = performance_report.get("skills_needing_improvement", [])

        for skill in needs_improvement:
            finding = ResearchFinding(
                title=f"Skill {skill.name} has low success rate",
                summary=f"Success rate: {skill.success_rate:.1%}, Usage: {skill.usage_count}",
                source="internal_metrics",
                relevance=0.9,
                impact="high",
                recommendations=[
                    f"Review and improve {skill.name} instructions",
                    "Analyze failed use cases for patterns",
                    "Consider adding more examples to the skill",
                ]
            )
            findings.append(finding)

        # Research new skill needs
        new_skills_needed = self._identify_skill_needs()
        for need in new_skills_needed:
            findings.append(ResearchFinding(
                title=f"Missing skill: {need['name']}",
                summary=need['description'],
                source="usage_analysis",
                relevance=0.8,
                impact="medium",
                recommendations=[
                    f"Create new skill: {need['name']}",
                    f"Define triggers: {need['triggers']}",
                    "Start with basic implementation",
                ]
            ))

        return findings

    async def _research_performance_improvements(self) -> List[ResearchFinding]:
        """Research performance improvement opportunities."""
        findings = []

        # Check agent performance
        stats = agent_registry.get_statistics()
        if stats.get("overall_success_rate", 0) < 0.8:
            findings.append(ResearchFinding(
                title="Overall success rate below threshold",
                summary=f"Current rate: {stats['overall_success_rate']:.1%}",
                source="agent_metrics",
                relevance=0.9,
                impact="high",
                recommendations=[
                    "Review failed tasks for patterns",
                    "Improve skill instructions based on failures",
                    "Consider adding retry logic or fallbacks",
                ]
            ))

        # Check for slow skills
        for skill in skill_store.get_all_skills():
            if skill.avg_execution_time > 120:  # > 2 minutes
                findings.append(ResearchFinding(
                    title=f"{skill.name} execution time high",
                    summary=f"Avg time: {skill.avg_execution_time:.1f}s",
                    source="metrics",
                    relevance=0.7,
                    impact="medium",
                    recommendations=[
                        "Optimize skill prompts",
                        "Consider caching common results",
                        "Reduce unnecessary model calls",
                    ]
                ))

        return findings

    async def _research_market_opportunities(self) -> List[ResearchFinding]:
        """Research market opportunities for the business."""
        findings = []

        # Research current tech trends
        try:
            trends = await self._fetch_tech_trends()
            for trend in trends:
                findings.append(ResearchFinding(
                    title=trend["title"],
                    summary=trend["summary"],
                    source=trend["source"],
                    relevance=trend["relevance"],
                    impact=trend["impact"],
                    recommendations=trend.get("recommendations", []),
                ))
        except Exception as e:
            logger.error(f"Failed to fetch tech trends: {e}")

        return findings

    async def _fetch_tech_trends(self) -> List[Dict[str, Any]]:
        """Fetch latest tech trends."""
        # This would integrate with web search APIs
        # For now, return placeholder
        return [
            {
                "title": "AI Agent frameworks maturity",
                "summary": "LangGraph, AutoGen, and CrewAI are becoming production-ready",
                "source": "industry_analysis",
                "relevance": 0.8,
                "impact": "medium",
                "recommendations": ["Evaluate current architecture against new patterns"],
            },
        ]

    def _identify_skill_needs(self) -> List[Dict[str, Any]]:
        """Identify skills that should be created."""
        current_skills = {s.id for s in skill_store.get_all_skills()}
        needed_skills = []

        # Check message patterns for unmet needs
        for msg in hub.get_message_history(limit=100):
            if msg.type == MessageType.QUERY:
                content = msg.content
                # Look for query types not covered by existing skills
                query_type = content.get("type", "")
                if query_type and query_type not in current_skills:
                    needed_skills.append({
                        "name": query_type,
                        "description": f"Handle {query_type} requests",
                        "triggers": [query_type.lower()],
                    })

        return needed_skills[:3]

    async def _share_findings(self, findings: List[ResearchFinding]):
        """Share findings with other agents via hub."""
        # Send to improvement agent
        await hub.send_message(
            sender=self.id,
            message_type=MessageType.RESEARCH_FINDING,
            content={
                "findings": [f.title for f in findings],
                "high_priority": [f.title for f in findings if f.impact == "high"],
            },
            recipient="improver-agent",
            priority=Priority.HIGH,
        )

    async def research_on_demand(
        self,
        research_type: ResearchType,
        topic: str,
        deep: bool = False
    ) -> ResearchReport:
        """Perform on-demand research."""
        report_id = f"research_{datetime.utcnow().timestamp()}"

        logger.info(f"Research Agent: Researching {research_type} on '{topic}'")

        findings = []

        if research_type == ResearchType.TECHNOLOGY:
            findings = await self._research_technology(topic, deep)
        elif research_type == ResearchType.MARKET:
            findings = await self._research_market(topic, deep)
        elif research_type == ResearchType.SKILL_GAP:
            findings = await self._research_skill_gaps()
        elif research_type == ResearchType.PERFORMANCE:
            findings = await self._research_performance_improvements()

        # Generate summary
        summary = self._generate_summary(findings)
        recommendations = list(set(
            rec for f in findings for rec in f.recommendations
        ))

        report = ResearchReport(
            id=report_id,
            type=research_type,
            topic=topic,
            findings=findings,
            summary=summary,
            recommendations=recommendations,
        )

        # Save report
        self._save_report(report)

        return report

    async def _research_technology(self, topic: str, deep: bool) -> List[ResearchFinding]:
        """Research a specific technology."""
        findings = []

        # Use web search
        try:
            async with httpx.AsyncClient() as client:
                # Search for relevant information
                response = await client.get(
                    "https://api.github.com/search/repositories",
                    params={"q": topic, "sort": "stars", "per_page": 5},
                    timeout=30,
                )

                if response.status_code == 200:
                    data = response.json()
                    for repo in data.get("items", [])[:5]:
                        findings.append(ResearchFinding(
                            title=repo.get("full_name", ""),
                            summary=repo.get("description", "")[:200],
                            source=f"github.com/{repo.get('full_name')}",
                            relevance=0.8,
                            impact="medium",
                            recommendations=[
                                f"Stars: {repo.get('stargazers_count')}",
                                f"Issues: {repo.get('open_issues_count')}",
                            ]
                        ))
        except Exception as e:
            logger.error(f"Technology research failed: {e}")

        return findings

    async def _research_market(self, topic: str, deep: bool) -> List[ResearchFinding]:
        """Research market for a topic."""
        # Placeholder for market research
        return [
            ResearchFinding(
                title=f"Market research: {topic}",
                summary="Market analysis needed",
                source="research_agent",
                relevance=0.7,
                impact="medium",
                recommendations=["Define target market", "Identify competitors"],
            )
        ]

    def _generate_summary(self, findings: List[ResearchFinding]) -> str:
        """Generate a text summary of findings."""
        if not findings:
            return "No significant findings."

        high = [f for f in findings if f.impact == "high"]
        medium = [f for f in findings if f.impact == "medium"]

        summary = f"Found {len(findings)} findings"
        if high:
            summary += f" ({len(high)} high impact)"
        summary += ": " + ", ".join([f.title for f in findings[:3]])

        return summary

    def _save_report(self, report: ResearchReport):
        """Save research report to disk."""
        report_file = self._research_dir / f"{report.id}.json"
        report_file.write_text(json.dumps({
            "id": report.id,
            "type": report.type,
            "topic": report.topic,
            "summary": report.summary,
            "findings": [
                {
                    "title": f.title,
                    "summary": f.summary,
                    "source": f.source,
                    "relevance": f.relevance,
                    "impact": f.impact,
                    "recommendations": f.recommendations,
                    "timestamp": f.timestamp.isoformat(),
                }
                for f in report.findings
            ],
            "recommendations": report.recommendations,
            "created_at": report.created_at.isoformat(),
            "agent_id": report.agent_id,
        }, indent=2))

        logger.info(f"Research Agent: Saved report {report.id}")

    def get_recent_reports(self, limit: int = 10) -> List[ResearchReport]:
        """Get recent research reports."""
        reports = []
        for file in sorted(self._research_dir.glob("research_*.json"), reverse=True)[:limit]:
            data = json.loads(file.read_text())
            reports.append(ResearchReport(
                id=data["id"],
                type=ResearchType(data["type"]),
                topic=data["topic"],
                findings=[],
                summary=data["summary"],
                recommendations=data.get("recommendations", []),
                created_at=datetime.fromisoformat(data["created_at"]),
            ))
        return reports


# Global research agent instance
research_agent = ResearchAgent()