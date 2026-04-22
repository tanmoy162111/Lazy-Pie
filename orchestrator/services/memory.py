import json
import aiofiles
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime


class ObsidianService:
    """
    Obsidian vault integration for persistent memory and knowledge base.
    Stores project context, agent memory, and system knowledge.
    """

    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path)
        self._ensure_vault()

    def _ensure_vault(self):
        """Ensure vault directories exist."""
        dirs = [
            "projects",
            "agents",
            "knowledge",
            "logs",
            "templates",
        ]
        for d in dirs:
            (self.vault_path / d).mkdir(parents=True, exist_ok=True)

    async def save_project_context(self, slug: str, context: Dict[str, Any]):
        """Save project context to Obsidian."""
        file_path = self.vault_path / "projects" / f"{slug}.md"
        content = self._context_to_markdown(slug, context)
        async with aiofiles.open(file_path, "w") as f:
            await f.write(content)

    def _context_to_markdown(self, slug: str, context: Dict[str, Any]) -> str:
        """Convert context dict to Obsidian markdown."""
        lines = [
            f"# {slug}",
            "",
            f"**Updated:** {datetime.utcnow().isoformat()}",
            "",
            "## Context",
            "",
        ]
        for key, value in context.items():
            lines.append(f"### {key}")
            lines.append("")
            if isinstance(value, dict):
                for k, v in value.items():
                    lines.append(f"- **{k}:** {v}")
            elif isinstance(value, list):
                for item in value:
                    lines.append(f"- {item}")
            else:
                lines.append(str(value))
            lines.append("")
        return "\n".join(lines)

    async def get_project_context(self, slug: str) -> Optional[Dict[str, Any]]:
        """Load project context from Obsidian."""
        file_path = self.vault_path / "projects" / f"{slug}.md"
        if not file_path.exists():
            return None

        async with aiofiles.open(file_path, "r") as f:
            content = await f.read()
            return self._markdown_to_context(content)

    def _markdown_to_context(self, content: str) -> Dict[str, Any]:
        """Parse Obsidian markdown back to context."""
        context = {}
        current_section = None
        current_items = []

        for line in content.split("\n"):
            if line.startswith("## "):
                if current_section:
                    context[current_section] = current_items
                current_section = line[3:].strip()
                current_items = []
            elif line.startswith("### "):
                key = line[4:].strip()
                context[key] = {}
            elif line.startswith("- **"):
                parts = line[4:].split(":**", 1)
                if len(parts) == 2:
                    if current_section not in context:
                        context[current_section] = {}
                    context[current_section][parts[0].strip()] = parts[1].strip()
            elif line.startswith("- "):
                current_items.append(line[2:].strip())

        if current_section and current_items:
            context[current_section] = current_items

        return context

    async def save_agent_memory(self, agent_name: str, memory: Dict[str, Any]):
        """Save agent memory for continuity."""
        file_path = self.vault_path / "agents" / f"{agent_name}.md"
        lines = [
            f"# Agent: {agent_name}",
            f"**Last Updated:** {datetime.utcnow().isoformat()}",
            "",
            "## Memory",
            "",
        ]
        for key, value in memory.items():
            lines.append(f"### {key}")
            lines.append(str(value))
            lines.append("")

        async with aiofiles.open(file_path, "w") as f:
            await f.write("\n".join(lines))

    async def get_agent_memory(self, agent_name: str) -> Optional[Dict[str, Any]]:
        """Retrieve agent memory."""
        file_path = self.vault_path / "agents" / f"{agent_name}.md"
        if not file_path.exists():
            return {}
        async with aiofiles.open(file_path, "r") as f:
            content = await f.read()
            return self._markdown_to_context(content)

    async def add_knowledge(self, topic: str, content: str):
        """Add to knowledge base."""
        file_path = self.vault_path / "knowledge" / f"{topic}.md"
        async with aiofiles.open(file_path, "a") as f:
            await f.write(f"\n\n---\n{content}")

    async def search_knowledge(self, query: str) -> List[str]:
        """Search knowledge base."""
        results = []
        knowledge_dir = self.vault_path / "knowledge"
        if not knowledge_dir.exists():
            return results

        for file_path in knowledge_dir.glob("*.md"):
            async with aiofiles.open(file_path, "r") as f:
                content = await f.read()
                if query.lower() in content.lower():
                    results.append(str(file_path.name))

        return results


def create_obsidian_service(vault_path: str) -> ObsidianService:
    """Factory function to create Obsidian service."""
    return ObsidianService(vault_path)
