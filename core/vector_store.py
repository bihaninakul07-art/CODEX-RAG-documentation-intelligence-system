"""
CODEX Vector Store
ChromaDB used as pure vector/metadata storage.
Embeddings are computed externally (Gemini) and passed in as raw lists.
This avoids ChromaDB's fragile embedding-function pipeline entirely.
"""

from __future__ import annotations
import os
import logging
from typing import Optional
import chromadb
from chromadb.config import Settings

from .parser import Chunk

logger = logging.getLogger(__name__)

COLLECTION_NAME = "codex_chunks"


class VectorStore:
    def __init__(self, persist_dir: str = "./data/chroma_db"):
        self.persist_dir = persist_dir
        os.makedirs(persist_dir, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"VectorStore ready — {self._collection.count()} chunks loaded")

    # ── write ──────────────────────────────────────────────────────────────────

    def add_chunks(self, chunks: list[Chunk], embeddings: list[list[float]]) -> None:
        """Store chunks with their pre-computed embeddings."""
        if not chunks:
            return
        assert len(chunks) == len(embeddings), "chunks/embeddings length mismatch"

        ids = [c.chunk_id for c in chunks]
        documents = [c.text for c in chunks]
        metadatas = [
            {
                "source": c.source,
                "doc_type": c.doc_type,
                "section": c.section or "",
                "page": c.page or 0,
                "char_start": c.char_start,
            }
            for c in chunks
        ]

        # Upsert in batches of 500
        batch_size = 500
        for i in range(0, len(ids), batch_size):
            self._collection.upsert(
                ids=ids[i : i + batch_size],
                embeddings=embeddings[i : i + batch_size],
                documents=documents[i : i + batch_size],
                metadatas=metadatas[i : i + batch_size],
            )
        logger.info(f"Stored {len(chunks)} chunks from '{chunks[0].source}'")

    def delete_source(self, filename: str) -> int:
        """Remove all chunks belonging to a document."""
        results = self._collection.get(where={"source": filename})
        ids = results.get("ids", [])
        if ids:
            self._collection.delete(ids=ids)
        logger.info(f"Deleted {len(ids)} chunks for '{filename}'")
        return len(ids)

    # ── read ───────────────────────────────────────────────────────────────────

    def semantic_search(
        self,
        query_embedding: list[float],
        top_k: int = 20,
        source_filter: Optional[list[str]] = None,
    ) -> list[dict]:
        """Return top_k chunks by cosine similarity."""
        where = {"source": {"$in": source_filter}} if source_filter else None
        kwargs = dict(
            query_embeddings=[query_embedding],
            n_results=min(top_k, max(1, self._collection.count())),
            include=["documents", "metadatas", "distances"],
        )
        if where:
            kwargs["where"] = where

        results = self._collection.query(**kwargs)

        hits = []
        for i, doc in enumerate(results["documents"][0]):
            hits.append({
                "text": doc,
                "metadata": results["metadatas"][0][i],
                "score": 1.0 - results["distances"][0][i],  # cosine → similarity
                "id": results.get("ids", [[]])[0][i] if results.get("ids") else "",
            })
        return hits

    def get_all_chunks_for_source(self, filename: str) -> list[dict]:
        """Retrieve every chunk for a given document (used by BM25 indexer)."""
        results = self._collection.get(
            where={"source": filename},
            include=["documents", "metadatas"],
        )
        chunks = []
        for i, doc in enumerate(results["documents"]):
            chunks.append({
                "text": doc,
                "metadata": results["metadatas"][i],
                "id": results["ids"][i],
            })
        return chunks

    def get_all_chunks(self) -> list[dict]:
        """Retrieve every stored chunk (for BM25 corpus rebuild)."""
        count = self._collection.count()
        if count == 0:
            return []
        results = self._collection.get(
            limit=count,
            include=["documents", "metadatas"],
        )
        return [
            {"text": doc, "metadata": results["metadatas"][i], "id": results["ids"][i]}
            for i, doc in enumerate(results["documents"])
        ]

    def get_all_with_embeddings(self) -> list[dict]:
        """Retrieve every chunk including its raw embedding vector (for the embedding-space viz)."""
        count = self._collection.count()
        if count == 0:
            return []
        results = self._collection.get(
            limit=count,
            include=["documents", "metadatas", "embeddings"],
        )
        return [
            {
                "text": doc,
                "metadata": results["metadatas"][i],
                "embedding": results["embeddings"][i],
                "id": results["ids"][i],
            }
            for i, doc in enumerate(results["documents"])
        ]

    def list_sources(self) -> list[str]:
        """Return unique document names currently in the store."""
        count = self._collection.count()
        if count == 0:
            return []
        results = self._collection.get(limit=count, include=["metadatas"])
        return sorted({m["source"] for m in results["metadatas"]})

    def count(self) -> int:
        return self._collection.count()
