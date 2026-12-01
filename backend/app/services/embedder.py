"""Embeddings service using sentence-transformers with pure-Python numpy fallback."""

from __future__ import annotations

import hashlib
import logging
import re
from typing import Any

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)

_model_instance: Any = None
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.-]*")


class _HashingEmbedder:
    """
    Pure-Python + NumPy 384-d normalized text embedder used when
    sentence-transformers (or its scipy dependency) is unavailable/blocked.
    """

    DIM = 384

    def _embed_one(self, text: str) -> np.ndarray:
        vec = np.zeros(self.DIM, dtype=np.float32)
        lowered = text.lower()
        tokens = _TOKEN_RE.findall(lowered)

        features: list[tuple[str, float]] = []
        for idx, tok in enumerate(tokens):
            features.append((f"w:{tok}", 1.5))
            if idx + 1 < len(tokens):
                features.append((f"bg:{tok}_{tokens[idx + 1]}", 1.0))
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    features.append((f"c3:{tok[i:i + 3]}", 0.35))

        for feat, weight in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            val = int.from_bytes(digest, "little")
            bucket = val % self.DIM
            sign = 1.0 if ((val >> 8) & 1) == 0 else -1.0
            vec[bucket] += sign * weight

        norm = float(np.linalg.norm(vec))
        if norm > 0.0:
            vec /= norm
        return vec

    def encode(self, texts: str | list[str], normalize_embeddings: bool = True) -> np.ndarray:
        if isinstance(texts, str):
            return self._embed_one(texts)
        if not texts:
            return np.zeros((0, self.DIM), dtype=np.float32)
        return np.vstack([self._embed_one(t) for t in texts])


def get_embedding_model() -> Any:
    """Lazy-load SentenceTransformer or fall back to pure-Python numpy embedder."""
    global _model_instance
    if _model_instance is None:
        try:
            from sentence_transformers import SentenceTransformer

            _model_instance = SentenceTransformer(settings.embedding_model_name)
            logger.info("Loaded SentenceTransformer model: %s", settings.embedding_model_name)
        except Exception as exc:
            logger.warning(
                "Falling back to pure-Python hashing embedder (SentenceTransformer unavailable: %s)",
                exc,
            )
            _model_instance = _HashingEmbedder()
    return _model_instance


class EmbeddingService:
    """Generates 384-dimensional dense vectors for text chunks and queries."""

    @classmethod
    def embed_texts(cls, texts: list[str]) -> list[list[float]]:
        """Encode a list of text strings into normalized vector embeddings."""
        if not texts:
            return []
        model = get_embedding_model()
        embeddings = model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    @classmethod
    def embed_query(cls, query: str) -> list[float]:
        """Encode a single requirement query string."""
        model = get_embedding_model()
        embedding = model.encode(query, normalize_embeddings=True)
        return embedding.tolist()
