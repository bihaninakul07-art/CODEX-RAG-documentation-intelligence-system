"""
CODEX Dependency Graph Builder
Extracts component/entity relationships from document chunks
and builds a graph structure for visualization.
"""

from __future__ import annotations
import json
import logging
import re
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)


def extract_graph(chunks: list[dict], llm) -> dict:
    """
    Use the LLM to extract entities and relationships from document chunks.
    Returns a graph dict: {nodes: [...], edges: [...]}
    """
    # Sample representative chunks across documents
    sources = defaultdict(list)
    for c in chunks:
        src = c.get("metadata", {}).get("source", "unknown")
        sources[src].append(c)

    # Take up to 5 chunks per source
    sample = []
    for src, src_chunks in sources.items():
        sample.extend(src_chunks[:5])

    # Format for LLM
    context_parts = []
    for c in sample[:30]:  # max 30 chunks total
        meta = c.get("metadata", {})
        context_parts.append(
            f"[{meta.get('source', '?')} › {meta.get('section', '')}]\n{c['text'][:500]}"
        )
    context = "\n\n---\n\n".join(context_parts)

    prompt = f"""Analyze the following documentation excerpts and extract a dependency graph.

DOCUMENTATION:
{context}

Return ONLY a valid JSON object (no markdown, no explanation) with this exact structure:
{{
  "nodes": [
    {{"id": "unique_id", "label": "Component Name", "type": "service|api|schema|config|doc|other", "source": "filename.ext"}}
  ],
  "edges": [
    {{"from": "node_id_1", "to": "node_id_2", "label": "relationship_type"}}
  ]
}}

Rules:
- Extract real technical entities: API endpoints, services, database tables, config files, libraries
- relationship_type examples: "calls", "depends_on", "defines", "references", "extends", "implements"
- Maximum 25 nodes and 30 edges
- Use snake_case for IDs
- Only include entities actually mentioned in the docs"""

    try:
        from .llm import LLMProvider
        raw = llm.complete("You are a JSON extraction engine. Return only valid JSON.", prompt, max_tokens=1500)
        # Strip any accidental markdown fences
        raw = raw.strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```[a-z]*\n?", "", raw)
            raw = re.sub(r"\n?```$", "", raw)
        graph = json.loads(raw)
        # Validate structure
        if "nodes" not in graph or "edges" not in graph:
            raise ValueError("Missing nodes or edges")
        return graph
    except Exception as e:
        logger.warning(f"Graph extraction failed: {e}")
        return _fallback_graph(chunks)


def _fallback_graph(chunks: list[dict]) -> dict:
    """Build a simple source-level co-reference graph when LLM extraction fails."""
    sources = list({c.get("metadata", {}).get("source", "unknown") for c in chunks})
    nodes = [
        {"id": f"doc_{i}", "label": src, "type": "doc", "source": src}
        for i, src in enumerate(sources)
    ]
    # Connect docs that share common terms (simple heuristic)
    edges = []
    if len(nodes) > 1:
        for i in range(len(nodes)):
            for j in range(i + 1, len(nodes)):
                edges.append({
                    "from": nodes[i]["id"],
                    "to": nodes[j]["id"],
                    "label": "co-indexed",
                })
    return {"nodes": nodes, "edges": edges}
