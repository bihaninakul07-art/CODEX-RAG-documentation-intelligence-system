# ⬡ CODEX — Technical Documentation Intelligence System

> A production-grade RAG application that doesn't just answer questions — it reasons across multiple documents, traces dependencies, detects contradictions, and generates structured analyses.

---

## 📌 Task 6: RAG Application — Submission

**Name:** [Your Name]  
**Deadline:** Monday, 6:00 PM  
**Repository:** [Your GitHub Link]

---

## 🧠 What is CODEX?

CODEX is a Retrieval-Augmented Generation (RAG) system built for technical documentation. Upload your PDFs, DOCX files, Markdown, code files, or plain text — and instead of a simple search box, you get an analyst that understands how your documents relate to each other.

It goes beyond basic Q&A. CODEX actively:
- Traces which parts of your system break if you change something
- Flags when two documents contradict each other
- Generates migration checklists pulled from your actual documentation
- Draws an interactive dependency graph of your components
- Produces an executive knowledge briefing from everything indexed

---

## ⚙️ RAG Pipeline

```
User uploads file
      ↓
parser.py — splits into overlapping chunks with metadata
      ↓
embeddings.py — converts chunks to vectors (fastembed, local)
      ↓
vector_store.py — stores vectors + metadata in ChromaDB
      ↓
                    User sends a query
                          ↓
              retriever.py — hybrid search
            ┌─────────────┴─────────────┐
         BM25                     Semantic cosine
      (keyword)                  (embedding similarity)
            └─────────────┬─────────────┘
                  RRF Fusion (reranking)
                          ↓
               Top K most relevant chunks
                          ↓
              analysis.py — builds LLM prompt
           with context + conversation history
                          ↓
                llm.py — Groq API call
                (llama-3.3-70b-versatile)
                          ↓
           Streamed response with source citations
```

---

## 🔧 Embedding Model

| Property | Value |
|---|---|
| Model | `BAAI/bge-small-en-v1.5` |
| Library | `fastembed` |
| Dimensions | 384 |
| Runs locally | ✅ No API key needed |
| Document task type | `RETRIEVAL_DOCUMENT` |
| Query task type | `RETRIEVAL_QUERY` |

Documents and queries use separate embedding modes — this meaningfully improves retrieval precision over using a single embedding type for both.

---

## 🗄️ Vector Database

**ChromaDB** — persistent, file-based vector store.

Key design decision: embeddings are computed externally by fastembed and passed into ChromaDB as raw float lists. This avoids ChromaDB's fragile built-in embedding pipeline that can break on cold start.

- Cosine similarity space
- Upsert in batches of 500
- Survives restarts (persisted to `./data/chroma_db/`)
- Per-document delete support

---

## 🔍 Retrieval: Hybrid Search with RRF

Most RAG systems use only semantic search. CODEX uses both:

**BM25 (keyword)** — exact term matching. Critical for technical queries like function names, field names, error codes, endpoint paths.

**Semantic (cosine similarity)** — conceptual matching. Finds relevant chunks even when exact terms differ.

**Reciprocal Rank Fusion** merges both result lists into a single ranked output:

```
RRF score = 0.7 × semantic_rank_score + 0.3 × bm25_rank_score
```

This consistently outperforms either method alone, especially on technical documentation.

---

## 🤖 LLM

| Property | Value |
|---|---|
| Provider | Groq |
| Model | `llama-3.3-70b-versatile` |
| Temperature | 0.2 (factual, low creativity) |
| Streaming | ✅ Token-by-token |
| Max tokens | 1500 (Q&A) / 2500 (analysis) |

---

## 🏗️ Architecture

```
codex/
├── app.py                  ← Streamlit UI (6 tabs, streaming, dark theme)
├── core/
│   ├── parser.py           ← Multi-format document parser
│   ├── embeddings.py       ← fastembed local embeddings
│   ├── vector_store.py     ← ChromaDB wrapper
│   ├── retriever.py        ← Hybrid BM25 + semantic + RRF
│   ├── llm.py              ← Groq LLM (streaming + non-streaming)
│   ├── analysis.py         ← Impact analysis, contradictions, checklists, briefings
│   └── graph.py            ← Dependency graph extractor
├── data/
│   └── chroma_db/          ← Persistent vector index
├── .env.example
└── requirements.txt
```

---

## ✅ Requirements Checklist

### Core Requirements
- [x] Accepts user queries
- [x] Custom knowledge base upload (PDF, DOCX, TXT, MD, and more)
- [x] Embeddings + vector database (fastembed + ChromaDB)
- [x] Responses grounded in retrieved context only
- [x] Source citations shown under every response
- [x] Polished, user-friendly frontend (dark-themed, 6-tab Streamlit UI)

### Bonus Features
- [x] Multiple document formats — PDF, DOCX, Markdown, TXT, Python, JS, TS, JSON, YAML, Go, Rust, Java
- [x] Hybrid search — BM25 + semantic with Reciprocal Rank Fusion
- [x] Conversation memory — last 3 turns injected into every prompt
- [x] Reranking — RRF re-scores all candidates before synthesis
- [x] Multi-document querying — retrieval spans all indexed documents simultaneously
- [x] Streaming responses — token-by-token via Groq
- [x] Document management — per-document toggle and delete in the sidebar

### Original Features (beyond the bonus list)
- [x] **Impact Analysis** — "What breaks if I change `user_id`?" traces the field across all documents and returns a structured risk report
- [x] **Contradiction Detection** — Scans all indexed docs for conflicting information and flags it explicitly
- [x] **Interactive Dependency Graph** — D3.js force-directed graph of components and relationships extracted by the LLM from your documentation

---

## 🚀 How to Run

### 1. Clone the repo
```bash
git clone <your-repo-url>
cd codex
```

### 2. Create a virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Set your Groq API key
```bash
cp .env.example .env
nano .env   # paste your key from console.groq.com/keys
export $(cat .env | xargs)
```

### 5. Run
```bash
streamlit run app.py
```

Opens at `http://localhost:8501`

---

## 📦 Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Frontend UI |
| `chromadb` | Vector database |
| `fastembed` | Local embeddings (no API key) |
| `rank-bm25` | BM25 keyword search |
| `groq` | LLM API (Groq / Llama 3.3) |
| `pypdf` | PDF parsing |
| `python-docx` | DOCX parsing |
| `numpy` | Vector math |

---

## 🎥 Demo

[Insert demo video link here]

## Bug fix log (continued)

### Dependency Graph tab rendering blank (RESOLVED)

**Root cause:** `core/graph.py`'s `extract_graph()` (both the LLM path and
`_fallback_graph()`) emits edges shaped like `{"from": ..., "to": ..., "label": ...}`.
The D3 code in `app.py` passed these straight into `d3.forceLink(graph.edges)`,
but `d3.forceLink`'s default accessors read `link.source` / `link.target` — not
`link.from` / `link.to`. Since every edge was missing those properties,
`forceLink`'s internal node lookup received `undefined` and threw
`Error: node not found: undefined` the moment the simulation was constructed —
*before* any node/link/label was ever appended to the `<svg>`. That's why the
node/edge count above the graph was always correct (pure Python, ran fine)
while the visualization area stayed empty (JS died on the first tick, silently,
inside the iframe).

Confirmed via a headless DOM (jsdom) test that reproduces exactly what
`st.components.v1.html()` renders:
- Original code → `Uncaught [Error: node not found: undefined]`, 0 circles appended.
- Fixed code → no errors, circles/lines/labels appended as expected.

**Fix:** remap edges before handing them to D3:
```js
const edges = graph.edges.map(e => ({...e, source: e.from, target: e.to}));
```
and use `edges` (not `graph.edges`) in `forceLink`, and the two `.data(...)` calls
for links/labels.

**Also fixed (defense-in-depth):** D3 v7.8.5 was loaded from
`cdnjs.cloudflare.com` inside the iframe on every render. That's a real failure
mode in its own right (ad blockers, corporate network policies, offline dev
environments) — flagged as hypothesis #1 in the original bug notes but not
confirmed as *the* cause here. Vendored `d3.min.js` locally at
`vendor/d3.min.js` and inlined it directly into the generated `<script>` tag via
`Path(__file__).parent / "vendor" / "d3.min.js"`, so the graph tab has zero
external network dependency at render time.
