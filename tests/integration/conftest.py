"""
Pytest configuration for E2E tests.
"""

import pytest
import os


def pytest_configure(config):
    """Configure pytest."""
    config.addinivalue_line("markers", "e2e: end-to-end integration tests")
    config.addinivalue_line("markers", "slow: tests that take time to run")


@pytest.fixture(scope="session")
def api_base_url():
    """Get API base URL from environment."""
    return os.getenv("API_URL", "http://localhost:8000")


@pytest.fixture(scope="session")
def ollama_base_url():
    """Get Ollama base URL from environment."""
    return os.getenv("OLLAMA_URL", "http://host.docker.internal:11434")