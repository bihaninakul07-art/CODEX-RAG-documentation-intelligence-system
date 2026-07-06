"""
CODEX Hybrid Retriever
Combines BM25 keyword search with semantic cosine similarity.
Uses Reciprocal Rank Fusion (RRF) to merge result lists.
Optional LLM-based reranking for high-precision queries.
"""

from __future__ import annotations
import json
import logging
from typing import Optional
from rank_bm25 import BM25Okapi

logger = logging.getLogger(__name__)

RRF_K = 60  # standard RRF constant
DEFAULT_RERANK_POOL = 20  # candidates pulled before reranking narrows to top_k


def _tokenize(text: str) -> list[str]:
    """Simple whitespace + lowercase tokenizer."""
    return text.lower().split()


def _rrf_score(rank: int, k: int = RRF_K) -> float:
    return 1.0 / (k + rank)


def rerank_with_llm(query: str, candidates: list[dict], llm, top_k: int) -> list[dict]:
    """
    Ask the LLM to reorder RRF candidates by actual relevance to the query.
    This catches cases where keyword/semantic overlap ranks a chunk highly
    but it doesn't really answer the question.

    Never raises: any failure (bad JSON, LLM error, empty candidates) falls
    back to the original RRF order truncated to top_k, so turning reranking
    on can only change ordering, never break retrieval.
    """
    if not candidates:
        return candidates[:top_k]
    if llm is None:
        return candidates[:top_k]

    numbered = "\n\n".join(
        f"[{i}] (source: {c.get('metadata', {}).get('source', '?')})\n{c['text'][:500]}"
        for i, c in enumerate(candidates)
    )
    system = (
        "You are a relevance-ranking assistant. You will be given a user query and a "
        "numbered list of text passages retrieved for it. Return ONLY a JSON array of the "
        "passage numbers, ordered from most to least relevant to the query. Include every "
        "number exactly once. Do not include any explanation, markdown, or text other than "
        "the JSON array."
    )
    user = f"Query: {query}\n\nPassages:\n{numbered}"

    try:
        raw = llm.complete(system, user, max_tokens=300).strip()
        if raw.startswith("```"):
            raw = raw.strip("`")
            if raw.lower().startswith("json"):
                raw = raw[4:]
            raw = raw.strip()
        order = json.loads(raw)
        if not isinstance(order, list):
            raise ValueError("reranker response was not a JSON array")

        seen: set[int] = set()
        reranked: list[dict] = []
        for idx in order:
            if isinstance(idx, int) and 0 <= idx < len(candidates) and idx not in seen:
                reranked.append(candidates[idx])
                seen.add(idx)
        # Anything the LLM omitted (shouldn't happen, but be defensive) keeps its RRF order.
        for i, c in enumerate(candidates):
            if i not in seen:
                reranked.append(c)
        return reranked[:top_k]
    except Exception as e:
        logger.warning(f"LLM rerank failed, falling back to RRF order: {e}")
        return candidates[:top_k]


class HybridRetriever:
    """
    Hybrid BM25 + semantic search with RRF fusion.
    The BM25 index is rebuilt whenever documents are added/removed.
    """

    def __init__(self, vector_store):
        self.vs = vector_store
        self._bm25: Optional[BM25Okapi] = None
        self._corpus: list[dict] = []  # [{text, metadata, id}]
        self._rebuild_index()

    def _rebuild_index(self) -> None:
        """Rebuild BM25 index from all chunks in the vector store."""
        self._corpus = self.vs.get_all_chunks()
        if not self._corpus:
            self._bm25 = None
            return
        tokenized = [_tokenize(c["text"]) for c in self._corpus]
        self._bm25 = BM25Okapi(tokenized)
        logger.info(f"BM25 index rebuilt: {len(self._corpus)} documents")

    def refresh(self) -> None:
        """Call after new documents are indexed."""
        self._rebuild_index()

    # ── search ─────────────────────────────────────────────────────────────────

    def search(
        self,
        query: str,
        query_embedding: list[float],
        top_k: int = 8,
        source_filter: Optional[list[str]] = None,
        semantic_weight: float = 0.7,
        rerank: bool = False,
        llm=None,
        rerank_pool: int = DEFAULT_RERANK_POOL,
    ) -> list[dict]:
        """
        Run hybrid search and return top_k results.
        semantic_weight controls the balance in RRF weighting (0=pure BM25, 1=pure semantic).

        If rerank=True and an llm is provided, RRF pulls `rerank_pool` candidates
        (>= top_k) and the LLM reorders them before truncating to top_k. This is
        strictly additive: rerank=False (the default) reproduces the exact prior
        behavior.
        """
        pool_size = max(top_k, rerank_pool) if rerank else top_k

        semantic_hits = self.vs.semantic_search(
            query_embedding, top_k=max(30, pool_size), source_filter=source_filter
        )
        bm25_hits = self._bm25_search(query, top_k=max(30, pool_size), source_filter=source_filter)

        # Build rank maps: chunk_id → rank
        sem_ranks = {h["id"]: i for i, h in enumerate(semantic_hits)}
        bm25_ranks = {h["id"]: i for i, h in enumerate(bm25_hits)}

        # All candidate IDs
        all_ids = set(sem_ranks) | set(bm25_ranks)

        # Merge into a single text/metadata lookup
        id_to_hit: dict[str, dict] = {}
        for h in semantic_hits + bm25_hits:
            if h["id"] not in id_to_hit:
                id_to_hit[h["id"]] = h

        # RRF fusion
        scored = []
        for cid in all_ids:
            sem_rank = sem_ranks.get(cid, len(semantic_hits) + 100)
            bm25_rank = bm25_ranks.get(cid, len(bm25_hits) + 100)
            rrf = (
                semantic_weight * _rrf_score(sem_rank)
                + (1 - semantic_weight) * _rrf_score(bm25_rank)
            )
            scored.append((rrf, id_to_hit[cid]))

        scored.sort(key=lambda x: x[0], reverse=True)
        pool = []
        for rrf, hit in scored[:pool_size]:
            hit = dict(hit)
            hit["rrf_score"] = rrf
            pool.append(hit)

        if rerank and llm is not None:
            results = rerank_with_llm(query, pool, llm, top_k)
        else:
            results = pool[:top_k]

        logger.debug(f"Hybrid search '{query[:50]}': {len(results)} results (rerank={rerank})")
        return results

    def _bm25_search(
        self,
        query: str,
        top_k: int = 30,
        source_filter: Optional[list[str]] = None,
    ) -> list[dict]:
        if not self._bm25 or not self._corpus:
            return []
        tokens = _tokenize(query)
        scores = self._bm25.get_scores(tokens)
        indexed = list(enumerate(scores))
        if source_filter:
            sources_set = set(source_filter)
            indexed = [
                (i, s)
                for i, s in indexed
                if self._corpus[i]["metadata"].get("source") in sources_set
            ]
        indexed.sort(key=lambda x: x[1], reverse=True)
        results = []
        for i, score in indexed[:top_k]:
            if score > 0:
                hit = dict(self._corpus[i])
                hit["score"] = float(score)
                results.append(hit)
        return results
