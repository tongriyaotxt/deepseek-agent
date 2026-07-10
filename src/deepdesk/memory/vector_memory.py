"""Vector-backed long-term memory using ChromaDB."""

import os
from typing import Any


def _default_embedding_function() -> Any:
    """Return a ChromaDB embedding function, falling back to a simple hash-based one."""
    try:
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

        return DefaultEmbeddingFunction()
    except Exception:
        return _HashEmbeddingFunction()


class _HashEmbeddingFunction:
    """Fallback embedding function using deterministic random projections.

    Not semantically meaningful, but allows ChromaDB to work offline without
    downloading sentence-transformers models.
    """

    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    def __call__(self, input: list[str]) -> list[list[float]]:  # noqa: A002
        import hashlib
        import math

        embeddings = []
        for text in input:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            vec = []
            for i in range(self.dim):
                # Use pairs of bytes to create signed normal-ish values.
                idx = (i * 2) % len(digest)
                val = int.from_bytes(digest[idx : idx + 2], "big") / 65535.0
                vec.append(math.cos(val * math.pi * 2))
            embeddings.append(vec)
        return embeddings


class VectorMemory:
    """Long-term vector memory for project knowledge and task experience."""

    def __init__(self, working_dir: str) -> None:
        self.working_dir = working_dir
        self.db_dir = os.path.join(working_dir, ".deepdesk", "vector_memory")
        os.makedirs(self.db_dir, exist_ok=True)

        import chromadb

        self.client = chromadb.PersistentClient(path=self.db_dir)
        self.embedding_fn = _default_embedding_function()
        self.project_collection = self.client.get_or_create_collection(
            name="project_knowledge",
            embedding_function=self.embedding_fn,
        )
        self.experience_collection = self.client.get_or_create_collection(
            name="task_experiences",
            embedding_function=self.embedding_fn,
        )

    def add_project_document(self, source: str, text: str) -> None:
        """Index a project document (README, architecture notes, etc.)."""
        doc_id = f"{source}_{hash(text) & 0xFFFFFFFF}"
        self.project_collection.add(
            ids=[doc_id],
            documents=[text],
            metadatas=[{"source": source, "type": "project_doc"}],
        )

    def add_experience(self, task: str, outcome: str, success: bool) -> None:
        """Store a distilled task experience."""
        import json

        doc_id = f"exp_{hash(task + outcome) & 0xFFFFFFFF}"
        self.experience_collection.add(
            ids=[doc_id],
            documents=[f"Task: {task}\nOutcome: {outcome}"],
            metadatas=[
                {
                    "task": task[:200],
                    "success": json.dumps(success),
                    "type": "experience",
                }
            ],
        )

    def retrieve(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Return relevant memories across all collections."""
        results: list[dict[str, Any]] = []
        for collection in (self.project_collection, self.experience_collection):
            try:
                hits = collection.query(query_texts=[query], n_results=top_k)
                docs = hits.get("documents", [[]])[0] or []  # type: ignore[index]
                metas = hits.get("metadatas", [[]])[0] or []  # type: ignore[index]
                for doc, meta in zip(docs, metas):
                    results.append({"text": doc, "metadata": meta})
            except Exception:
                continue
        return results
