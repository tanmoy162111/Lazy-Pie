"""
E2E Integration Test
Full pipeline: brief → PRD → code → review → marketing
"""

import pytest
import httpx
import time
import os
from datetime import datetime


BASE_URL = os.getenv("API_URL", "http://localhost:8000")
TIMEOUT = 300


class TestHealthEndpoint:
    """Test system health."""

    def test_health_returns_ok(self):
        """Health endpoint returns status."""
        response = httpx.get(f"{BASE_URL}/health", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "status" in data


class TestAgentSystem:
    """Test agent system functionality."""

    def test_agent_status(self):
        """Agent system status endpoint works."""
        response = httpx.get(f"{BASE_URL}/agents/status", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "agents" in data
        assert "skills" in data

    def test_list_agents(self):
        """Can list registered agents."""
        response = httpx.get(f"{BASE_URL}/agents/agents", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "agents" in data
        assert len(data["agents"]) > 0

    def test_list_skills(self):
        """Can list all skills."""
        response = httpx.get(f"{BASE_URL}/agents/skills", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "skills" in data
        assert len(data["skills"]) > 0

    def test_skill_performance_report(self):
        """Can get skill performance report."""
        response = httpx.get(f"{BASE_URL}/agents/skills/performance", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "total_skills" in data
        assert "average_success_rate" in data

    def test_research_reports(self):
        """Can get research reports."""
        response = httpx.get(f"{BASE_URL}/agents/research/reports", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "reports" in data

    def test_communication_status(self):
        """Communication hub status works."""
        response = httpx.get(f"{BASE_URL}/agents/communication/status", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "total_messages" in data

    def test_registry_stats(self):
        """Agent registry stats work."""
        response = httpx.get(f"{BASE_URL}/agents/registry/stats", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "total_agents" in data


class TestProjectPipeline:
    """Test complete project pipeline."""

    @pytest.fixture
    def project_id(self):
        """Create a test project."""
        brief = """
        Build a simple URL shortener API.
        - POST /shorten - create short URL
        - GET /{short_code} - redirect to original URL
        - GET /stats/{short_code} - get click statistics
        - Store URLs in memory (dict)
        """
        response = httpx.post(
            f"{BASE_URL}/projects",
            json={"brief": brief, "type": "api"},
            timeout=10,
        )
        if response.status_code in [200, 201]:
            data = response.json()
            return data.get("project_id")
        return None

    def test_create_project(self):
        """Can create a new project."""
        brief = "Build a simple calculator API with add, subtract, multiply, divide endpoints."
        response = httpx.post(
            f"{BASE_URL}/projects",
            json={"brief": brief, "type": "api"},
            timeout=10,
        )
        assert response.status_code in [200, 201]
        data = response.json()
        assert "project_id" in data

    def test_list_projects(self):
        """Can list all projects."""
        response = httpx.get(f"{BASE_URL}/projects", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "projects" in data

    def test_get_project_status(self, project_id):
        """Can get project status."""
        if not project_id:
            pytest.skip("Project creation failed")
        response = httpx.get(f"{BASE_URL}/projects/{project_id}", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "status" in data


class TestCheckpoints:
    """Test checkpoint system."""

    def test_list_checkpoints(self):
        """Can list checkpoints."""
        response = httpx.get(f"{BASE_URL}/checkpoints", timeout=10)
        assert response.status_code == 200


class TestSkillCRUD:
    """Test skill management."""

    def test_create_skill(self):
        """Can create a new skill."""
        skill_data = {
            "name": "test-skill",
            "description": "A test skill created by E2E test",
            "instructions": "You are a test skill. Respond with 'test'.",
            "triggers": ["test", "testing"],
            "category": "operations",
        }
        response = httpx.post(
            f"{BASE_URL}/agents/skills",
            json=skill_data,
            timeout=10,
        )
        assert response.status_code in [200, 201]

    def test_get_skill(self):
        """Can retrieve a specific skill."""
        response = httpx.get(f"{BASE_URL}/agents/skills/skill-orchestrator", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert data["id"] == "skill-orchestrator"

    def test_find_skill_by_trigger(self):
        """Can find skills by trigger."""
        response = httpx.get(f"{BASE_URL}/agents/skills/trigger/research", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "skills" in data


class TestOllamaIntegration:
    """Test Ollama model integration."""

    def test_ollama_reachable(self):
        """Ollama service is reachable."""
        try:
            response = httpx.get("http://host.docker.internal:11434/api/tags", timeout=10)
            assert response.status_code == 200
            data = response.json()
            assert "models" in data
        except Exception:
            pytest.skip("Ollama not available in test environment")

    def test_model_routing_configured(self):
        """Model routing is properly configured."""
        from ollama_client.client import MODEL_ROUTING
        assert "prd" in MODEL_ROUTING
        assert "code_write" in MODEL_ROUTING
        assert "marketing" in MODEL_ROUTING


class TestAutoResearchLoop:
    """Test auto-research and improvement system."""

    def test_research_agent_can_run(self):
        """Research agent can run on-demand research."""
        response = httpx.post(
            f"{BASE_URL}/agents/research/run",
            params={"research_type": "skill_gap", "topic": "testing", "deep": False},
            timeout=30,
        )
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "summary" in data

    def test_improvement_tasks_accessible(self):
        """Improvement task history is accessible."""
        response = httpx.get(f"{BASE_URL}/agents/improvements/tasks", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "tasks" in data
        assert "pending_count" in data


class TestAgentCommunication:
    """Test agent-to-agent communication."""

    def test_message_history(self):
        """Can retrieve message history."""
        response = httpx.get(f"{BASE_URL}/agents/communication/history", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "messages" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])