import pytest
from pathlib import Path
from services.obsidian_service import ObsidianService, create_obsidian_service
import tempfile
import asyncio


@pytest.fixture
def temp_vault():
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.mark.asyncio
class TestObsidianService:
    async def test_initialization(self, temp_vault):
        service = ObsidianService(temp_vault)
        initialized = await service.initialize()
        
        assert initialized is True
        assert temp_vault.exists()
    
    async def test_create_note(self, temp_vault):
        service = ObsidianService(temp_vault)
        await service.initialize()
        
        path = await service.create_note(
            "test",
            "test-note",
            "# Test Content",
            {"tags": ["test"]}
        )
        
        assert path.exists()
        assert path.name == "test-note.md"
    
    async def test_read_note(self, temp_vault):
        service = ObsidianService(temp_vault)
        await service.initialize()
        
        await service.create_note("test", "test-note", "# Test Content")
        content = await service.read_note("test", "test-note")
        
        assert content is not None
        assert "Test Content" in content
    
    async def test_update_note(self, temp_vault):
        service = ObsidianService(temp_vault)
        await service.initialize()
        
        await service.create_note("test", "test-note", "# Original")
        await service.update_note("test", "test-note", "# Updated")
        content = await service.read_note("test", "test-note")
        
        assert "Updated" in content
    
    async def test_search_notes(self, temp_vault):
        service = ObsidianService(temp_vault)
        await service.initialize()
        
        await service.create_note("test", "note1", "content about python")
        await service.create_note("test", "note2", "content about js")
        
        results = await service.search_notes("python")
        
        assert len(results) >= 1
        assert any(r["filename"] == "note1" for r in results)
    
    async def test_create_agent_note(self, temp_vault):
        service = ObsidianService(temp_vault)
        await service.initialize()
        
        path = await service.create_agent_note(
            "engineering.lead",
            "Engineering Lead",
            "Lead Engineer",
            "Engineering"
        )
        
        assert path.exists()
        content = path.read_text()
        assert "Engineering Lead" in content
    
    async def test_create_project_note(self, temp_vault):
        service = ObsidianService(temp_vault)
        await service.initialize()
        
        path = await service.create_project_note(
            1,
            "Build a website",
            "upwork",
            "$500",
            "Build a React website"
        )
        
        assert path.exists()
        content = path.read_text()
        assert "Build a website" in content