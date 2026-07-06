"""
CODEX Analysis Engine
Powers proactive document intelligence:
  - Cross-document dependency tracing
  - Breaking-change / impact analysis
  - Contradiction & staleness detection
  - Migration checklist generation
  - Risk briefing generation
"""

from __future__ import annotations
import logging
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)


# ── prompt builders ────────────────────────────────────────────────────────────

SYSTEM_ANALYST = """You are CODEX, a senior technical documentation analyst.
You reason carefully across multiple documents, tracing dependencies, spotting 
contradictions, and explaining impacts in concrete, actionable terms.
Cite specific document names and section names when referencing source material.
Be precise, structured, and never invent information not present in the provided context."""


def _fmt_chunks(chunks: list[dict]) -> str:
    """Format retrieved chunks into a readable context block."""
    parts = []
    for i, c in enumerate(chunks, 1):
        meta = c.get("metadata", {})
        source = meta.get("source", "unknown")
        section = meta.get("section", "")
        page = meta.get("page", 0)
        loc = f"[{source}"
        if section:
            loc += f" › {section}"
        if page:
            loc += f" p.{page}"
        loc += "]"
        parts.append(f"--- Chunk {i} {loc} ---\n{c['text']}")
    return "\n\n".join(parts)


# ── core analysis functions ────────────────────────────────────────────────────

def answer_question(
    question: str,
    chunks: list[dict],
    llm,
    conversation_history: list[dict] = None,
    expert_mode: bool = True,
) -> str:
    """Grounded Q&A with citation awareness and conversation memory."""
    context = _fmt_chunks(chunks)
    history_text = ""
    if conversation_history:
        recent = conversation_history[-6:]  # last 3 turns
        history_text = "\n".join(
            f"{'User' if m['role'] == 'user' else 'CODEX'}: {m['content']}"
            for m in recent
        )

    mode_instruction = (
        "Answer concisely and technically — the user is an expert."
        if expert_mode
        else "Explain clearly for someone new to this codebase. Use plain language and analogies where helpful."
    )

    prompt = f"""{mode_instruction}

CONVERSATION SO FAR:
{history_text or "(no prior context)"}

RETRIEVED DOCUMENTATION CONTEXT:
{context}

USER QUESTION: {question}

Answer the question using ONLY the provided documentation context.
For each claim, note which document it comes from (e.g. "(api_spec.md)").
If the context doesn't contain enough information, say so explicitly."""

    return llm.complete(SYSTEM_ANALYST, prompt, max_tokens=1500)


def stream_answer(
    question: str,
    chunks: list[dict],
    llm,
    conversation_history: list[dict] = None,
    expert_mode: bool = True,
):
    """Streaming version of answer_question."""
    context = _fmt_chunks(chunks)
    history_text = ""
    if conversation_history:
        recent = conversation_history[-6:]
        history_text = "\n".join(
            f"{'User' if m['role'] == 'user' else 'CODEX'}: {m['content']}"
            for m in recent
        )

    mode_instruction = (
        "Answer concisely and technically — the user is an expert."
        if expert_mode
        else "Explain clearly for someone new to this codebase."
    )

    prompt = f"""{mode_instruction}

CONVERSATION SO FAR:
{history_text or "(no prior context)"}

RETRIEVED DOCUMENTATION CONTEXT:
{context}

USER QUESTION: {question}

Answer using ONLY the provided context. Cite document sources inline."""

    yield from llm.stream(SYSTEM_ANALYST, prompt, max_tokens=1500)


def analyze_impact(field_or_endpoint: str, chunks: list[dict], llm) -> str:
    """
    Breaking-change impact analysis.
    "What breaks if I change X?" across all uploaded documents.
    """
    context = _fmt_chunks(chunks)
    prompt = f"""A developer wants to understand the impact of changing: "{field_or_endpoint}"

DOCUMENTATION CONTEXT (search results across all uploaded documents):
{context}

Produce a structured impact analysis:

## Impact Analysis: {field_or_endpoint}

### Direct References Found
List every document/section that directly mentions or uses this field/endpoint.

### Downstream Effects
What other components, services, or flows are affected? Trace the dependency chain.

### Risk Level
LOW / MEDIUM / HIGH — justify with specific evidence from the docs.

### Recommended Actions
Concrete, ordered list of what a developer must update.

Be specific. Name the exact documents and sections. Do not generalize."""

    return llm.complete(SYSTEM_ANALYST, prompt, max_tokens=2000)


def detect_contradictions(chunks: list[dict], llm) -> str:
    """
    Scan retrieved chunks for contradictory or stale information across documents.
    """
    context = _fmt_chunks(chunks)
    prompt = f"""Review the following documentation excerpts from multiple documents.
Identify any contradictions, inconsistencies, or staleness signals.

DOCUMENTATION CONTEXT:
{context}

Produce a structured contradiction report:

## Contradiction & Staleness Report

### Contradictions Found
For each contradiction:
- **Topic**: what the disagreement is about
- **Document A**: [name] says: [quote/paraphrase]  
- **Document B**: [name] says: [quote/paraphrase]
- **Severity**: LOW / MEDIUM / HIGH

### Potentially Stale Content
Flag any sections that appear outdated relative to other docs.

### Consistent Across Documents
Briefly note what IS consistent (for confidence building).

If no contradictions are found, say so clearly."""

    return llm.complete(SYSTEM_ANALYST, prompt, max_tokens=2000)


def generate_migration_checklist(change_description: str, chunks: list[dict], llm) -> str:
    """
    Generate a structured migration/update checklist from documentation context.
    """
    context = _fmt_chunks(chunks)
    prompt = f"""A developer is making the following change: "{change_description}"

RELEVANT DOCUMENTATION:
{context}

Generate a comprehensive migration checklist based strictly on the documentation above.

## Migration Checklist: {change_description}

For each item, specify:
- [ ] **Action** — what to do
  - *Source*: which document this comes from
  - *Priority*: MUST / SHOULD / CONSIDER

Group items by category (e.g., API Changes, Database Migrations, Config Updates, Testing).

End with a "Pre-flight Check" section of things to verify before deploying."""

    return llm.complete(SYSTEM_ANALYST, prompt, max_tokens=2500)


def build_dependency_summary(all_chunks: list[dict], llm) -> str:
    """
    Build a high-level dependency map from all indexed documents.
    Called during document ingestion to generate the initial briefing.
    """
    # Summarize what we have — use a sample to stay within context limits
    sample = all_chunks[:40] if len(all_chunks) > 40 else all_chunks
    context = _fmt_chunks(sample)

    sources = list({c.get("metadata", {}).get("source", "") for c in all_chunks})
    sources_list = "\n".join(f"  - {s}" for s in sorted(sources))

    prompt = f"""You have indexed the following documents:
{sources_list}

Here is a sample of the content:
{context}

Generate a Knowledge Briefing:

## CODEX Knowledge Briefing

### Documents Indexed
Brief one-line description of each document's purpose.

### Key Concepts & Components
What are the main technical entities (APIs, services, schemas, configs) mentioned across these docs?

### Cross-Document Relationships  
Which documents reference the same components? List dependency links.

### Potential Risk Areas
Any areas where docs seem incomplete, vague, or potentially conflicting?

### Suggested Queries
3-5 specific, useful questions the user could ask based on what's in these docs."""

    return llm.complete(SYSTEM_ANALYST, prompt, max_tokens=2500)


def generate_risk_briefing(chunks: list[dict], llm) -> str:
    """Alias for contract/policy use case — same underlying logic as dependency_summary."""
    context = _fmt_chunks(chunks[:40])
    prompt = f"""Analyze these document excerpts and generate an executive risk briefing.

DOCUMENT CONTENT:
{context}

## Risk Briefing

### Key Obligations & Deadlines
Extract any dates, deadlines, renewal terms, or time-sensitive obligations.

### High-Risk Clauses / Sections
Flag anything that could create legal, operational, or compliance risk.

### Conflicts Between Documents  
Note any contradictory terms or requirements across different documents.

### Recommended Actions
Prioritized list of items requiring immediate attention."""

    return llm.complete(SYSTEM_ANALYST, prompt, max_tokens=2000)
