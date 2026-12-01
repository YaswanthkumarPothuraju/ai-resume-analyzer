"""
Pure-Python vector store using numpy cosine similarity.
Replaces ChromaDB — zero C++ compilation needed.

Storage layout (in-memory class store, keyed by session -> candidate):
  _store[session_id][candidate_id] = [
      {"chunk_id": str, "text": str, "embedding": np.ndarray, "metadata": dict}, ...
  ]
"""
from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

import numpy as np

from app.services.chunker import ResumeChunk
from app.services.embedder import EmbeddingService

logger = logging.getLogger(__name__)


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Return cosine similarity between two 1-D vectors."""
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0.0:
        return 0.0
    return float(np.dot(a, b) / denom)


class VectorStoreService:
    """
    Pure-Python numpy vector store with strict session + candidate isolation.
    Uses EmbeddingService (all-MiniLM-L6-v2) for dense embeddings.
    """

    _store: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(
        lambda: defaultdict(list)
    )

    @classmethod
    def store_candidate_chunks(
        cls,
        session_id: str,
        candidate_id: str,
        chunks: list[ResumeChunk],
    ) -> int:
        """Embed and store section-aware chunks for one candidate."""
        if not chunks:
            return 0

        texts = [c.text for c in chunks]
        embeddings = EmbeddingService.embed_texts(texts)

        records = []
        for chunk, emb in zip(chunks, embeddings):
            records.append(
                {
                    "chunk_id": chunk.chunk_id,
                    "text": chunk.text,
                    "embedding": np.array(emb, dtype=np.float32),
                    "metadata": {
                        "session_id": session_id,
                        "candidate_id": candidate_id,
                        "section": chunk.section,
                        "page_number": chunk.page_number or 1,
                    },
                }
            )

        cls._store[session_id][candidate_id] = records
        logger.debug(
            "Stored %d chunks -> session=%s candidate=%s",
            len(records),
            session_id,
            candidate_id,
        )
        return len(records)

    @classmethod
    def retrieve_relevant_chunks(
        cls,
        session_id: str,
        candidate_id: str,
        query: str,
        top_k: int = 3,
    ) -> list[dict[str, Any]]:
        """
        Return up to top_k most-similar chunks for a given session and candidate.
        Each item has keys: text, similarity, metadata.
        """
        records = cls._store.get(session_id, {}).get(candidate_id, [])
        if not records:
            return []

        q_vec = np.array(EmbeddingService.embed_query(query), dtype=np.float32)
        scored = [
            (rec, _cosine_similarity(q_vec, rec["embedding"])) for rec in records
        ]
        scored.sort(key=lambda item: item[1], reverse=True)

        return [
            {
                "text": rec["text"],
                "similarity": max(0.0, min(1.0, score)),
                "metadata": rec["metadata"],
            }
            for rec, score in scored[:top_k]
        ]

    @classmethod
    def delete_session_vectors(cls, session_id: str) -> int:
        """Purge all stored vectors for a screening session."""
        candidates = cls._store.pop(session_id, {})
        logger.info("Purged session %s vectors (%d candidates)", session_id, len(candidates))
        return len(candidates)

    @classmethod
    def chunk_count(cls, session_id: str, candidate_id: str) -> int:
        return len(cls._store.get(session_id, {}).get(candidate_id, []))
