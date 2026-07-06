"""
CODEX Embeddings
Uses fastembed (local, no API key) with BAAI/bge-small-en-v1.5.
No external API calls required for embeddings.
"""

from __future__ import annotations
import logging
import numpy as np
from fastembed import TextEmbedding

logger = logging.getLogger(__name__)

EMBED_MODEL = "BAAI/bge-small-en-v1.5"
EMBED_DIM = 384
BATCH_SIZE = 64


class Embedder:
    def __init__(self):
        logger.info(f"Loading embedding model: {EMBED_MODEL}")
        self._model = TextEmbedding(model_name=EMBED_MODEL)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Embed a list of document chunks.

        fastembed returns numpy float32 arrays. ChromaDB's embedding
        validation rejects float32 (it expects plain Python floats /
        float64), so each vector is upcast before being converted to a list.
        """
        texts = [t[:4000] for t in texts]
        return [
            v.astype(np.float64).tolist()
            for v in self._model.embed(texts, batch_size=BATCH_SIZE)
        ]

    def embed_query(self, query: str) -> list[float]:
        """Embed a single search query."""
        vec = list(self._model.query_embed(query))[0]
        return vec.astype(np.float64).tolist()
