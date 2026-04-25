from typing import Optional
from datetime import datetime, UTC
import logging

from agents.base import Feedback
from db.schema import LearningLog, db_session

logger = logging.getLogger(__name__)


class SelfLearning:
    def __init__(self, session_factory=None):
        self._session_factory = session_factory
        self._feedback_logs = []
        self._performance_metrics = {}
        self._improvement_suggestions = []
        if session_factory:
            self._load_from_db()

    def _load_from_db(self):
        from db.schema import LearningLog
        session = self._session_factory()
        try:
            for log in session.query(LearningLog).all():
                self._feedback_logs.append({
                    "agent_id": log.agent_id,
                    "content": log.feedback,
                    "score": log.score,
                    "created_at": log.timestamp.isoformat() if log.timestamp else None,
                })
                metrics = self._performance_metrics.setdefault(log.agent_id, {
                    "total_feedback": 0,
                    "avg_score": 0.0,
                    "scores": [],
                })
                metrics["total_feedback"] += 1
                if log.score is not None:
                    metrics["scores"].append(log.score)
            for metrics in self._performance_metrics.values():
                if metrics["scores"]:
                    metrics["avg_score"] = sum(metrics["scores"]) / len(metrics["scores"])
        finally:
            session.close()

    async def record_feedback(self, feedback: Feedback) -> dict:
        self._feedback_logs.append(feedback.model_dump())
        if self._session_factory:
            try:
                with db_session(self._session_factory) as session:
                    session.add(LearningLog(
                        agent_id=feedback.agent_id,
                        feedback=feedback.content,
                        score=feedback.score,
                        timestamp=datetime.now(UTC),
                    ))
            except Exception as e:
                logger.error(f"Failed to persist feedback: {e}")
        
        if feedback.agent_id not in self._performance_metrics:
            self._performance_metrics[feedback.agent_id] = {
                "total_feedback": 0,
                "avg_score": 0.0,
                "scores": []
            }
        
        metrics = self._performance_metrics[feedback.agent_id]
        metrics["total_feedback"] += 1
        metrics["scores"].append(feedback.score)
        metrics["avg_score"] = sum(metrics["scores"]) / len(metrics["scores"])
        
        logger.info(f"Recorded feedback for {feedback.agent_id}: {feedback.score}")
        
        if feedback.score < 0.7:
            await self._generate_improvement_suggestion(feedback)
        
        return {"status": "recorded", "score": feedback.score}
    
    async def _generate_improvement_suggestion(self, feedback: Feedback) -> dict:
        suggestion = {
            "agent_id": feedback.agent_id,
            "issue": feedback.content,
            "suggestion": "Review and improve performance",
            "priority": "high" if feedback.score < 0.5 else "medium",
            "created_at": datetime.now(UTC).isoformat()
        }
        
        self._improvement_suggestions.append(suggestion)
        
        return suggestion
    
    async def get_agent_performance(self, agent_id: str) -> Optional[dict]:
        if agent_id not in self._performance_metrics:
            return None
        
        metrics = self._performance_metrics[agent_id]
        
        return {
            "agent_id": agent_id,
            "total_feedback": metrics["total_feedback"],
            "average_score": metrics["avg_score"],
            "trend": self._calculate_trend(agent_id)
        }
    
    def _calculate_trend(self, agent_id: str) -> str:
        if agent_id not in self._performance_metrics:
            return "unknown"
        
        scores = self._performance_metrics[agent_id].get("scores", [])
        
        if len(scores) < 2:
            return "insufficient_data"
        
        recent = scores[-3:]
        if recent[-1] > recent[0]:
            return "improving"
        elif recent[-1] < recent[0]:
            return "declining"
        return "stable"
    
    async def get_all_metrics(self) -> dict:
        return {
            "agents_tracked": len(self._performance_metrics),
            "total_feedback": len(self._feedback_logs),
            "agent_metrics": self._performance_metrics
        }
    
    def get_suggestions(self, agent_id: Optional[str] = None) -> list[dict]:
        if agent_id:
            return [s for s in self._improvement_suggestions if s.get("agent_id") == agent_id]
        return self._improvement_suggestions.copy()
    
    async def checkpoint_state(self, agent_id: str, state: dict) -> dict:
        checkpoint = {
            "agent_id": agent_id,
            "state": state,
            "timestamp": datetime.now(UTC).isoformat()
        }
        
        logger.info(f"Checkpoint created for {agent_id}")
        return checkpoint


async def create_self_learning(session_factory=None) -> SelfLearning:
    return SelfLearning(session_factory=session_factory)


if __name__ == "__main__":
    import asyncio
    
    async def main():
        learning = await create_self_learning()
        
        feedback = Feedback(
            agent_id="engineer.1",
            content="Good code quality",
            score=0.85,
            source="review"
        )
        
        result = await learning.record_feedback(feedback)
        print(f"Result: {result}")
        
        performance = await learning.get_agent_performance("engineer.1")
        print(f"Performance: {performance}")
    
    asyncio.run(main())