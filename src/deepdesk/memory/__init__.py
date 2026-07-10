"""Hierarchical memory for the agent."""

import json
import os
from dataclasses import dataclass, field
from typing import Any

from deepdesk.memory.vector_memory import VectorMemory


@dataclass
class Memory:
    project: dict[str, Any] = field(default_factory=dict)
    session: dict[str, Any] = field(default_factory=dict)
    user: dict[str, Any] = field(default_factory=dict)


class MemoryManager:
    """Manages project, session, user, and long-term vector memory."""

    def __init__(self, working_dir: str, enable_vector_memory: bool = True) -> None:
        self.working_dir = working_dir
        self.memory_dir = os.path.join(working_dir, ".deepdesk")
        os.makedirs(self.memory_dir, exist_ok=True)
        self.project_path = os.path.join(self.memory_dir, "project_memory.json")
        self.user_path = os.path.join(self.memory_dir, "user_memory.json")
        self.memory = self._load()
        self.vector_memory = VectorMemory(working_dir) if enable_vector_memory else None

    def _load(self) -> Memory:
        project = self._load_json(self.project_path)
        user = self._load_json(self.user_path)
        return Memory(project=project, session={}, user=user)

    def _load_json(self, path: str) -> dict[str, Any]:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return json.load(f)  # type: ignore[no-any-return]
        return {}

    def _save_json(self, path: str, data: dict[str, Any]) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def save(self) -> None:
        self._save_json(self.project_path, self.memory.project)
        self._save_json(self.user_path, self.memory.user)

    def get_project_context(self) -> str:
        files = []
        for name in os.listdir(self.working_dir):
            if name.startswith("."):
                continue
            files.append(name)
        return f"Project files: {', '.join(files)}"

    def retrieve_relevant_memories(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Retrieve long-term memories relevant to the current query."""
        if self.vector_memory is None:
            return []
        return self.vector_memory.retrieve(query, top_k=top_k)

    def format_memories(self, query: str, top_k: int = 3) -> str:
        """Format retrieved memories for injection into the agent prompt."""
        memories = self.retrieve_relevant_memories(query, top_k=top_k)
        if not memories:
            return ""
        lines = ["\nRelevant past experience/project knowledge:"]
        for i, mem in enumerate(memories, 1):
            text = mem.get("text", "").replace("\n", " ")
            meta = mem.get("metadata", {})
            source = meta.get("source", meta.get("type", "memory"))
            lines.append(f"{i}. [{source}] {text}")
        return "\n".join(lines)

    def add_project_document(self, source: str, text: str) -> None:
        """Index a project document into long-term memory."""
        if self.vector_memory is not None:
            self.vector_memory.add_project_document(source, text)

    def add_experience(self, task: str, outcome: str, success: bool) -> None:
        """Store a task experience into long-term memory."""
        if self.vector_memory is not None:
            self.vector_memory.add_experience(task, outcome, success)
