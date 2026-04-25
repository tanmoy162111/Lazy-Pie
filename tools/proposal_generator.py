from enum import Enum
from typing import Optional
from datetime import datetime, UTC
from pydantic import BaseModel, Field
import logging

logger = logging.getLogger(__name__)


class ProposalStatus(str, Enum):
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SUBMITTED = "submitted"
    WON = "won"
    LOST = "lost"


class Proposal(BaseModel):
    id: int
    project_id: int
    project_title: str
    content: str = ""
    cover_letter: str = ""
    timeline: str = ""
    budget_estimate: str = ""
    status: ProposalStatus = ProposalStatus.DRAFT
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    submitted_at: Optional[datetime] = None
    feedback: Optional[str] = None
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "project_id": self.project_id,
            "project_title": self.project_title,
            "content": self.content,
            "cover_letter": self.cover_letter,
            "timeline": self.timeline,
            "budget_estimate": self.budget_estimate,
            "status": self.status.value,
            "created_at": self.created_at.isoformat()
        }


class ProposalGenerator:
    def __init__(self):
        self._proposals = []
        self._proposal_count = 0
    
    async def generate_proposal(
        self,
        project_title: str,
        project_description: str,
        skills_required: list[str],
        budget: str
    ) -> Proposal:
        self._proposal_count += 1
        
        cover_letter = f"""Dear Client,

I am excited to submit my proposal for your {project_title} project.

EXPERIENCE:
I have extensive experience in {', '.join(skills_required)}. I have successfully delivered similar projects to satisfied clients.

APPROACH:
1. Initial discussion and requirements gathering
2. Development and regular updates
3. Testing and quality assurance
4. Final delivery with documentation

TIMELINE:
I estimate this project will take 2-4 weeks depending on scope.

Best regards,
AI Development Team
"""
        
        content = f"""## Project: {project_title}

## Requirements
{project_description}

## Technical Approach
- Skills: {', '.join(skills_required)}
- Modern best practices
- Clean, maintainable code

## Timeline Estimate
2-4 weeks

## Budget
{budget}
"""
        
        proposal = Proposal(
            id=self._proposal_count,
            project_id=self._proposal_count,
            project_title=project_title,
            content=content,
            cover_letter=cover_letter,
            timeline="2-4 weeks",
            budget_estimate=budget
        )
        
        self._proposals.append(proposal)
        
        logger.info(f"Generated proposal #{proposal.id}: {project_title}")
        return proposal
    
    async def update_proposal_status(
        self,
        proposal_id: int,
        status: ProposalStatus
    ) -> Optional[Proposal]:
        for proposal in self._proposals:
            if proposal.id == proposal_id:
                proposal.status = status
                if status == ProposalStatus.SUBMITTED:
                    proposal.submitted_at = datetime.now(UTC)
                return proposal
        return None
    
    def get_pending_proposals(self) -> list[Proposal]:
        return [p for p in self._proposals if p.status == ProposalStatus.PENDING_APPROVAL]
    
    def get_submitted_proposals(self) -> list[Proposal]:
        return [p for p in self._proposals if p.status == ProposalStatus.SUBMITTED]
    
    def get_all_proposals(self) -> list[Proposal]:
        return self._proposals.copy()
    
    def get_win_rate(self) -> float:
        submitted = self.get_submitted_proposals()
        if not submitted:
            return 0.0
        
        won = [p for p in submitted if p.status == ProposalStatus.WON]
        return len(won) / len(submitted) if submitted else 0.0


async def create_proposal_generator() -> ProposalGenerator:
    return ProposalGenerator()


if __name__ == "__main__":
    import asyncio
    
    async def main():
        generator = await create_proposal_generator()
        
        proposal = await generator.generate_proposal(
            project_title="Build React Website",
            project_description="Need a modern React website with TypeScript",
            skills_required=["React", "TypeScript", "Node.js"],
            budget="$2000"
        )
        
        print(f"Created proposal: {proposal.id}")
        print(f"Status: {proposal.status.value}")
        print(f"Win rate: {generator.get_win_rate():.1%}")
    
    asyncio.run(main())