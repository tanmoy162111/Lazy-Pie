import asyncio
import json
import re
from pathlib import Path
from datetime import datetime, UTC
from typing import Optional, List
import hashlib


class WriteQueue:
    def __init__(self):
        self._queue: list[callable] = []
        self._running = False

    async def enqueue(self, fn: callable) -> None:
        await asyncio.to_thread(fn)
    
    async def enqueue_sync(self, fn: callable) -> None:
        self._queue.append(fn)
        if not self._running:
            asyncio.create_task(self._process())
    
    async def _process(self):
        self._running = True
        while self._queue:
            task = self._queue.pop(0)
            await task()
            await asyncio.sleep(0.01)
        self._running = False


class ObsidianService:
    def __init__(self, vault_path: Optional[Path] = None):
        self.vault_path = vault_path
        self.write_queue = WriteQueue()
        self._locks: dict[str, asyncio.Lock] = {}
        self._lock_semaphore = asyncio.Semaphore(1)
    
    async def initialize(self) -> bool:
        if not self.vault_path:
            return False
        
        if not self.vault_path.exists():
            self.vault_path.mkdir(parents=True, exist_ok=True)
            await self._create_company_structure()
        
        return True
    
    async def _create_company_structure(self):
        folders = [
            "company",
            "departments",
            "projects",
            "proposals",
            "agents",
            "skills",
            "knowledge",
            "meetings",
            "notes"
        ]
        
        for folder in folders:
            folder_path = self.vault_path / folder
            folder_path.mkdir(parents=True, exist_ok=True)
            
            readme = folder_path / "README.md"
            readme.write_text(f"# {folder.replace('_', ' ').title()}\n\nAuto-generated company {folder}.\n")
    
    def _get_file_lock(self, file_path: str) -> asyncio.Lock:
        if file_path not in self._locks:
            self._locks[file_path] = asyncio.Lock()
        return self._locks[file_path]
    
    async def create_note(
        self,
        folder: str,
        filename: str,
        content: str,
        frontmatter: Optional[dict] = None
    ) -> Path:
        if not self.vault_path:
            raise ValueError("Obsidian vault not initialized")
        
        folder_path = self.vault_path / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        
        note_path = folder_path / f"{filename}.md"
        
        full_content = self._format_note(content, frontmatter)
        
        lock = self._get_file_lock(str(note_path))
        async with lock:
            note_path.write_text(full_content, encoding="utf-8")
        
        return note_path
    
    def _format_note(self, content: str, frontmatter: Optional[dict] = None) -> str:
        lines = []
        
        if frontmatter:
            lines.append("---")
            for key, value in frontmatter.items():
                if isinstance(value, (list, dict)):
                    lines.append(f"{key}: {json.dumps(value)}")
                else:
                    lines.append(f"{key}: {value}")
            lines.append("---")
            lines.append("")
        
        lines.append(content)
        return "\n".join(lines)
    
    async def read_note(self, folder: str, filename: str) -> Optional[str]:
        if not self.vault_path:
            return None
        
        note_path = self.vault_path / folder / f"{filename}.md"
        
        if not note_path.exists():
            return None
        
        content = note_path.read_text(encoding="utf-8")
        
        if content.startswith("---"):
            parts = content.split("---", 2)
            if len(parts) >= 3:
                return parts[2].strip()
        
        return content.strip()
    
    async def update_note(
        self,
        folder: str,
        filename: str,
        content: str,
        frontmatter: Optional[dict] = None
    ) -> Path:
        return await self.create_note(folder, filename, content, frontmatter)
    
    async def search_notes(self, query: str, folder: Optional[str] = None) -> list[dict]:
        if not self.vault_path:
            return []
        
        results = []
        search_path = self.vault_path / folder if folder else self.vault_path
        
        if not search_path.exists():
            return results
        
        for md_file in search_path.rglob("*.md"):
            try:
                content = md_file.read_text(encoding="utf-8").lower()
                if query.lower() in content:
                    results.append({
                        "path": str(md_file.relative_to(self.vault_path)),
                        "filename": md_file.stem,
                        "folder": md_file.parent.name
                    })
            except Exception:
                continue
        
        return results
    
    async def link_notes(
        self,
        source_folder: str,
        source_file: str,
        target_folder: str,
        target_file: str,
        link_text: Optional[str] = None
    ) -> str:
        link = f"[[{target_folder}/{target_file}]]"
        
        if not link_text:
            link_text = target_file
        
        full_link = f"[{link_text}]({link})"
        
        if not self.vault_path:
            return full_link
        
        source_path = self.vault_path / source_folder / f"{source_file}.md"
        
        if source_path.exists():
            content = source_path.read_text(encoding="utf-8")
            if link not in content:
                content += f"\n\n{full_link}"
                source_path.write_text(content, encoding="utf-8")
        
        return full_link
    
    async def create_agent_note(
        self,
        agent_id: str,
        name: str,
        role: str,
        department: str,
        manager_id: Optional[str] = None
    ) -> Path:
        frontmatter = {
            "agent_id": agent_id,
            "name": name,
            "role": role,
            "department": department,
            "manager": manager_id,
            "created": datetime.now(UTC).isoformat(),
            "status": "active"
        }
        
        content = f"""# {name}

## Role
{role}

## Department
{department}

## Manager
{manager_id or "None (reports to Board)"}

## Activity Log

### {datetime.now(UTC).strftime("%Y-%m-%d")}
- Agent initialized
"""
        
        return await self.create_note("agents", agent_id.replace(".", "-"), content, frontmatter)
    
    async def log_directive(
        self,
        directive_id: int,
        content: str,
        source: str
    ) -> Path:
        frontmatter = {
            "directive_id": directive_id,
            "source": source,
            "status": "in_progress",
            "created": datetime.now(UTC).isoformat()
        }
        
        md_content = f"""# Directive #{directive_id}

## Content
{content}

## Source
{source}

## Status
In Progress

## Progress

"""
        
        return await self.create_note("company/directives", f"directive-{directive_id}", md_content, frontmatter)
    
    async def create_project_note(
        self,
        project_id: int,
        title: str,
        platform: str,
        budget: str,
        description: str
    ) -> Path:
        frontmatter = {
            "project_id": project_id,
            "platform": platform,
            "budget": budget,
            "status": "discovered",
            "created": datetime.now(UTC).isoformat()
        }
        
        content = f"""# {title}

## Platform
{platform}

## Budget
{budget}

## Description
{description}

## Status
Discovered

## Proposals

"""
        
        return await self.create_note("projects", f"project-{project_id}", content, frontmatter)
    
    async def create_proposal_note(
        self,
        proposal_id: int,
        project_title: str,
        content: str
    ) -> Path:
        frontmatter = {
            "proposal_id": proposal_id,
            "status": "draft",
            "created": datetime.now(UTC).isoformat()
        }
        
        md_content = f"""# Proposal for: {project_title}

## Content
{content}

## Status
Draft

## Feedback

"""
        
        return await self.create_note("proposals", f"proposal-{proposal_id}", md_content, frontmatter)


async def create_obsidian_service(vault_path: Optional[str] = None) -> ObsidianService:
    service = ObsidianService(Path(vault_path) if vault_path else None)
    await service.initialize()
    return service


if __name__ == "__main__":
    import sys
    
    vault_path = sys.argv[1] if len(sys.argv) > 1 else None
    
    if vault_path:
        service = ObsidianService(Path(vault_path))
        asyncio.run(service.initialize())
        print(f"Obsidian vault initialized: {vault_path}")
    else:
        print("Usage: python obsidian_service.py <vault_path>")