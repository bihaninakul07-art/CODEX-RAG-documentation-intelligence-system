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
                    RRF Fusion
                          ↓
        (optional) LLM reranks the pooled candidates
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
├── app.py                  ← Streamlit UI (7 tabs, streaming, dark theme, optional password gate)
├── core/
│   ├── parser.py           ← Multi-format document parser
│   ├── embeddings.py       ← fastembed local embeddings
│   ├── vector_store.py     ← ChromaDB wrapper
│   ├── retriever.py        ← Hybrid BM25 + semantic + RRF + optional LLM reranking
│   ├── llm.py              ← Groq LLM (streaming + non-streaming)
│   ├── analysis.py         ← Impact analysis, contradictions, checklists, briefings
│   └── graph.py            ← Dependency graph extractor
├── vendor/
│   └── d3.min.js           ← D3.js, vendored locally (no CDN dependency at runtime)
├── data/
│   └── chroma_db/          ← Persistent vector index
├── .env                    ← Your local secrets (GROQ_API_KEY, optional APP_PASSWORD) — not committed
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
- [x] Source citations shown under every response, with confidence scores
- [x] Polished, user-friendly frontend (dark-themed, 7-tab Streamlit UI)

### Bonus Features
- [x] Multiple document formats — PDF, DOCX, Markdown, TXT, Python, JS, TS, JSON, YAML, Go, Rust, Java
- [x] Hybrid search — BM25 + semantic with Reciprocal Rank Fusion
- [x] Conversation memory — last 3 turns injected into every prompt
- [x] Reranking — optional LLM-based reranking (toggle in Settings): pulls a larger candidate pool from RRF, then has the LLM reorder it by actual relevance before answering. Falls back safely to RRF order if the LLM call fails.
- [x] Multi-document querying — retrieval spans all indexed documents simultaneously
- [x] Streaming responses — token-by-token via Groq
- [x] Document management — per-document toggle and delete in the sidebar
- [x] Authentication — optional password gate via the `APP_PASSWORD` environment variable; the app runs with no login wall if it's left unset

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
```
`app.py` calls `load_dotenv()` on startup, so anything in `.env` is picked up
automatically — no manual `export` needed. Optionally set `APP_PASSWORD` in
the same file to require a login screen; leave it blank to skip auth entirely.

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
| `python-dotenv` | Loads `.env` (API key, optional password) into the environment |
| `chromadb` | Vector database |
| `fastembed` | Local embeddings (no API key) |
| `rank-bm25` | BM25 keyword search |
| `groq` | LLM API (Groq / Llama 3.3) |
| `pypdf` | PDF parsing |
| `python-docx` | DOCX parsing |
| `numpy` | Vector math |
| `plotly` | Embedding Space scatter plot |
| `scikit-learn` | PCA dimensionality reduction for the embedding scatter plot |

---
