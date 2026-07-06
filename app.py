"""
CODEX — Technical Documentation Intelligence System
Main Streamlit Application
"""

import streamlit as st
import logging
import os
import json
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Load variables from a .env file (if present) into the process environment.
# Without this, `.env` is just an inert text file — os.environ.get() never
# sees it, no matter what it contains.
load_dotenv(Path(__file__).parent / ".env")

# ── page config (must be first) ───────────────────────────────────────────────
st.set_page_config(
    page_title="CODEX",
    page_icon="⬡",
    layout="wide",
    initial_sidebar_state="expanded",
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root {
--bg: #0a0e14; --bg-elev: #10151d; --bg-card: #131a24;
--border: #232c3a; --border-hover: #3a4759;
--accent: #58a6ff; --accent-glow: rgba(88,166,255,0.35);
--accent2: #a371f7; --good: #3fb950; --warn: #ffa657; --bad: #f85149;
--text: #e6edf3; --text-dim: #8b949e; --text-faint: #576174;
}
html, body, .stApp {
background: radial-gradient(circle at 15% 0%, #0f1b2e 0%, #0a0e14 45%) fixed;
color: var(--text); font-family: 'Inter', sans-serif;
}
code, pre, .chunk-ref, .source-badge { font-family: 'JetBrains Mono', monospace !important; }
::-webkit-scrollbar { width: 9px; height: 9px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: #2a3341; border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: #3a4759; }
section[data-testid="stSidebar"] {
background: linear-gradient(180deg, #0d131c 0%, #0a0e14 100%);
border-right: 1px solid var(--border);
}
#MainMenu, footer { visibility: hidden; }
/* ── header ─────────────────────────────────────────────────────────── */
.codex-header {
display: flex; align-items: center; justify-content: space-between; gap: 16px;
padding: 10px 4px 22px 4px; border-bottom: 1px solid var(--border); margin-bottom: 24px;
}
.codex-header-left { display: flex; align-items: center; gap: 14px; }
.codex-logo {
font-size: 2.1rem; width: 52px; height: 52px; display: flex; align-items: center; justify-content: center;
border-radius: 14px; background: linear-gradient(135deg, rgba(88,166,255,0.18), rgba(163,113,247,0.18));
border: 1px solid var(--border-hover); box-shadow: 0 0 24px var(--accent-glow);
}
.codex-title {
font-size: 1.55rem; font-weight: 800; letter-spacing: -0.03em; line-height: 1.1;
background: linear-gradient(90deg, #79c0ff, #a371f7); -webkit-background-clip: text;
-webkit-text-fill-color: transparent; background-clip: text;
}
.codex-sub { font-size: 0.8rem; color: var(--text-dim); margin-top: 2px; }
.codex-stat-strip { display: flex; gap: 10px; }
.codex-stat-chip {
background: var(--bg-card); border: 1px solid var(--border); border-radius: 10px;
padding: 6px 14px; text-align: center; min-width: 64px;
}
.codex-stat-chip .n { font-weight: 700; font-size: 1.05rem; color: var(--accent); font-family: 'JetBrains Mono', monospace; }
.codex-stat-chip .l { font-size: 0.65rem; color: var(--text-faint); text-transform: uppercase; letter-spacing: 0.05em; }
/* ── cards / badges ─────────────────────────────────────────────────── */
.codex-card {
background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px;
padding: 16px 20px; margin: 8px 0; transition: border-color .15s ease, transform .15s ease;
}
.codex-card:hover { border-color: var(--border-hover); }
.codex-card h4 { color: var(--accent); margin: 0 0 8px 0; font-size: 0.85rem; letter-spacing: 0.06em; text-transform: uppercase; }
.source-badge {
display: inline-flex; align-items: center; gap: 5px; background: #16202c; border: 1px solid var(--border);
border-radius: 6px; padding: 3px 10px; font-size: 0.72rem; color: #a8b3c1; margin: 3px 4px 0 0;
}
.score-badge {
display: inline-block; padding: 0 5px; border-radius: 4px; font-size: 0.65rem; font-weight: 600;
background: rgba(63,185,80,0.15); color: var(--good); margin-left: 4px;
}
.doc-chip {
display: inline-flex; align-items: center; gap: 4px; background: #131c28; border: 1px solid var(--border);
border-radius: 999px; padding: 2px 10px 2px 6px; font-size: 0.72rem; color: var(--text-dim); margin: 2px 3px 2px 0;
}
.analysis-box {
background: linear-gradient(180deg, #0f1a26 0%, #0d1620 100%); border-left: 3px solid var(--accent);
border-radius: 4px 12px 12px 4px; padding: 18px 22px; margin: 12px 0;
white-space: pre-wrap; font-size: 0.9rem; line-height: 1.7; box-shadow: 0 4px 24px rgba(0,0,0,0.25);
}
/* ── chat ───────────────────────────────────────────────────────────── */
.chat-row { display: flex; gap: 10px; margin: 10px 0; align-items: flex-start; }
.chat-row.user { flex-direction: row-reverse; }
.chat-avatar {
flex-shrink: 0; width: 30px; height: 30px; border-radius: 9px; display: flex; align-items: center;
justify-content: center; font-size: 0.95rem; margin-top: 2px;
}
.chat-avatar.user { background: #21262d; border: 1px solid var(--border); }
.chat-avatar.assistant { background: linear-gradient(135deg, rgba(88,166,255,0.25), rgba(163,113,247,0.25)); border: 1px solid var(--accent); }
.user-msg {
background: #171d27; border: 1px solid var(--border);
border-radius: 12px 12px 2px 12px; padding: 11px 16px; max-width: 72%; color: var(--text);
}
.assistant-msg {
background: linear-gradient(180deg, #0e1c2c 0%, #0c1826 100%); border: 1px solid #1f3f61;
border-radius: 12px 12px 12px 2px; padding: 11px 16px; max-width: 78%; color: var(--text);
box-shadow: 0 2px 16px rgba(88,166,255,0.06);
}
.cursor-blink { display: inline-block; width: 7px; height: 1em; background: var(--accent); margin-left: 2px; animation: blink 0.9s steps(1) infinite; vertical-align: text-bottom; }
@keyframes blink { 50% { opacity: 0; } }
/* ── status pill ────────────────────────────────────────────────────── */
.status-pill {
display: inline-flex; align-items: center; gap: 6px; padding: 4px 12px; border-radius: 20px;
font-size: 0.72rem; font-weight: 600; letter-spacing: 0.04em;
}
.status-ready { background: rgba(63,185,80,0.12); color: var(--good); border: 1px solid rgba(63,185,80,0.4); }
.status-empty { background: #1a212c; color: var(--text-faint); border: 1px solid var(--border); }
.dot { width: 7px; height: 7px; border-radius: 50%; background: var(--good); box-shadow: 0 0 8px var(--good); animation: pulse 1.6s ease-in-out infinite; }
@keyframes pulse { 0%,100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.5; transform: scale(0.8); } }
.chunk-ref { font-size: 0.72rem; color: var(--text-faint); margin-top: 8px; }
/* ── stat cards (briefing) ──────────────────────────────────────────── */
.stat-card {
background: var(--bg-card); border: 1px solid var(--border); border-radius: 14px;
padding: 18px 20px; text-align: center; transition: transform .15s ease, border-color .15s ease;
}
.stat-card:hover { transform: translateY(-2px); border-color: var(--border-hover); }
.stat-card .num {
font-size: 2rem; font-weight: 800; font-family: 'JetBrains Mono', monospace;
background: linear-gradient(90deg, #79c0ff, #a371f7); -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.stat-card .label { font-size: 0.72rem; color: var(--text-dim); text-transform: uppercase; letter-spacing: 0.06em; margin-top: 4px; }
/* ── tabs ───────────────────────────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] { background: transparent; border-bottom: 1px solid var(--border); gap: 4px; }
.stTabs [data-baseweb="tab"] { color: var(--text-dim); font-weight: 500; transition: color .15s ease; }
.stTabs [data-baseweb="tab"]:hover { color: var(--text); }
.stTabs [data-baseweb="tab"][aria-selected="true"] { color: var(--accent); border-bottom: 2px solid var(--accent); }
/* ── inputs / buttons ───────────────────────────────────────────────── */
.stButton button {
background: #161d27; color: var(--text); border: 1px solid var(--border); border-radius: 8px;
font-weight: 500; transition: all .15s ease;
}
.stButton button:hover { background: #1c2531; border-color: var(--border-hover); transform: translateY(-1px); }
.stButton button[kind="primary"] {
background: linear-gradient(90deg, #1f6feb, #7c4dee); border: none; box-shadow: 0 2px 16px rgba(88,166,255,0.25);
}
.stButton button[kind="primary"]:hover { box-shadow: 0 4px 22px rgba(88,166,255,0.4); transform: translateY(-1px); }
.stTextInput input, .stTextArea textarea, .stChatInput textarea {
background: var(--bg-elev) !important; color: var(--text) !important;
border: 1px solid var(--border) !important; border-radius: 8px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus { border-color: var(--accent) !important; }
hr { border-color: var(--border); }
</style>
""", unsafe_allow_html=True)


# ── session state ─────────────────────────────────────────────────────────────
def _init_state():
    defaults = {
        "initialized": False,
        "embedder": None,
        "vector_store": None,
        "retriever": None,
        "llm": None,
        "conversation": [],
        "indexed_docs": [],
        "briefing": None,
        "expert_mode": True,
        "active_sources": [],
        "rerank_enabled": False,
        "authenticated": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init_state()


# ── authentication (optional) ──────────────────────────────────────────────────
# Gated by APP_PASSWORD. If it's unset, the app behaves exactly as before (no
# login wall) — this keeps local/demo usage frictionless while letting anyone
# who wants access control turn it on with one env var.
_app_password = os.environ.get("APP_PASSWORD", "")

def _login_gate():
    st.markdown(
        '<div class="codex-header" style="border-bottom:none;justify-content:center;">'
        '<div class="codex-header-left" style="justify-content:center;">'
        '<span class="codex-logo">⬡</span>'
        '<div><div class="codex-title">CODEX</div>'
        '<div class="codex-sub">Technical Documentation Intelligence System</div></div>'
        '</div></div>',
        unsafe_allow_html=True,
    )
    _, mid, _ = st.columns([1, 1.2, 1])
    with mid:
        st.markdown("#### 🔒 Sign in to continue")
        with st.form("login_form"):
            pw = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Unlock", use_container_width=True)
        if submitted:
            if pw == _app_password:
                st.session_state.authenticated = True
                st.rerun()
            else:
                st.error("Incorrect password.")
    st.stop()

if _app_password and not st.session_state.authenticated:
    _login_gate()


# ── auto-initialize on startup ────────────────────────────────────────────────
def initialize_system():
    """Initialize using GROQ_API_KEY from environment."""
    try:
        import sys
        sys.path.insert(0, str(Path(__file__).parent))
        from core.embeddings import Embedder
        from core.vector_store import VectorStore
        from core.retriever import HybridRetriever
        from core.llm import LLMProvider

        groq_key = os.environ.get("GROQ_API_KEY", "")
        if not groq_key:
            return False, "GROQ_API_KEY environment variable not set."

        with st.spinner("Loading embedding model…"):
            st.session_state.embedder = Embedder()

        st.session_state.vector_store = VectorStore(persist_dir="./data/chroma_db")
        st.session_state.retriever = HybridRetriever(st.session_state.vector_store)
        st.session_state.llm = LLMProvider(api_key=groq_key)
        st.session_state.initialized = True
        st.session_state.indexed_docs = st.session_state.vector_store.list_sources()
        st.session_state.active_sources = list(st.session_state.indexed_docs)
        return True, ""
    except Exception as e:
        logger.exception("Init error")
        return False, str(e)


if not st.session_state.initialized:
    ok, err = initialize_system()
    if not ok:
        st.error(f"⚠️ Startup failed: {err}\n\nMake sure `GROQ_API_KEY` is set in your environment or `.env` file, then restart.")
        st.stop()


# ── document indexing ─────────────────────────────────────────────────────────
def index_document(uploaded_file) -> bool:
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from core.parser import parse_uploaded_bytes

    vs = st.session_state.vector_store
    embedder = st.session_state.embedder
    filename = uploaded_file.name
    data = uploaded_file.read()

    try:
        if filename in vs.list_sources():
            vs.delete_source(filename)
        chunks = parse_uploaded_bytes(filename, data)
        if not chunks:
            st.warning(f"No text extracted from {filename}")
            return False
        texts = [c.text for c in chunks]
        embeddings = embedder.embed_documents(texts)
        vs.add_chunks(chunks, embeddings)
        st.session_state.retriever.refresh()
        if filename not in st.session_state.indexed_docs:
            st.session_state.indexed_docs.append(filename)
        if filename not in st.session_state.active_sources:
            st.session_state.active_sources.append(filename)
        return True
    except Exception as e:
        st.error(f"Failed to index {filename}: {e}")
        logger.exception(f"Indexing error for {filename}")
        return False


def remove_document(filename: str):
    vs = st.session_state.vector_store
    deleted = vs.delete_source(filename)
    st.session_state.retriever.refresh()
    if filename in st.session_state.indexed_docs:
        st.session_state.indexed_docs.remove(filename)
    if filename in st.session_state.active_sources:
        st.session_state.active_sources.remove(filename)
    return deleted


# ── search helper ─────────────────────────────────────────────────────────────
def retrieve(query: str, top_k: int = 8, rerank: Optional[bool] = None) -> list[dict]:
    embedder = st.session_state.embedder
    retriever = st.session_state.retriever
    active = st.session_state.active_sources or None
    q_emb = embedder.embed_query(query)
    use_rerank = st.session_state.get("rerank_enabled", False) if rerank is None else rerank
    return retriever.search(
        query=query,
        query_embedding=q_emb,
        top_k=top_k,
        source_filter=active if active else None,
        rerank=use_rerank,
        llm=st.session_state.llm if use_rerank else None,
    )


_FILE_ICONS = {
    "pdf": "📕", "docx": "📘", "md": "📝", "txt": "📄",
    "py": "🐍", "js": "📜", "ts": "📜", "json": "🧩",
    "yaml": "⚙️", "yml": "⚙️", "go": "🐹", "rs": "🦀", "java": "☕",
}
def _file_icon(name: str) -> str:
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    return _FILE_ICONS.get(ext, "📄")


# ── sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ⬡ CODEX")
    st.markdown("*Documentation Intelligence*")
    st.markdown("---")

    if _app_password:
        if st.button("🔓 Log out", use_container_width=True):
            st.session_state.authenticated = False
            st.rerun()
        st.markdown("---")

    if st.session_state.initialized:
        st.markdown('<span class="status-pill status-ready"><span class="dot"></span> READY · GROQ</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-pill status-empty">○ NOT READY</span>', unsafe_allow_html=True)

    st.markdown("---")

    # Document management
    st.markdown("### 📁 Documents")

    uploaded = st.file_uploader(
        "Upload documents",
        type=["pdf", "docx", "md", "txt", "py", "js", "ts", "json", "yaml", "yml", "go", "rs", "java"],
        accept_multiple_files=True,
    )
    if uploaded:
        for f in uploaded:
            if f.name not in st.session_state.indexed_docs:
                with st.spinner(f"Indexing {f.name}…"):
                    if index_document(f):
                        st.success(f"✓ {f.name}")

    if st.session_state.indexed_docs:
        st.markdown(f"**{len(st.session_state.indexed_docs)} document(s) indexed**")
        vs = st.session_state.vector_store
        for doc in st.session_state.indexed_docs:
            n_chunks = len(vs.get_all_chunks_for_source(doc)) if vs else 0
            active = doc in st.session_state.active_sources
            border = "var(--accent)" if active else "var(--border)"
            st.markdown(
                f'<div class="codex-card" style="padding:10px 14px;margin:6px 0;border-color:{border};">'
                f'<div style="display:flex;align-items:center;gap:8px;">'
                f'<span style="font-size:1.1rem;">{_file_icon(doc)}</span>'
                f'<div style="flex:1;min-width:0;">'
                f'<div style="font-size:0.85rem;color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">{doc}</div>'
                f'<div style="font-size:0.7rem;color:var(--text-faint);">{n_chunks} chunks indexed</div>'
                f'</div></div></div>',
                unsafe_allow_html=True,
            )
            col1, col2 = st.columns([4, 1])
            with col1:
                toggled = st.checkbox("Active in search", value=active, key=f"src_toggle_{doc}")
                if toggled and doc not in st.session_state.active_sources:
                    st.session_state.active_sources.append(doc)
                elif not toggled and doc in st.session_state.active_sources:
                    st.session_state.active_sources.remove(doc)
            with col2:
                if st.button("✕", key=f"del_{doc}", help=f"Remove {doc}"):
                    n = remove_document(doc)
                    st.success(f"Removed {n} chunks")
                    st.rerun()
    else:
        st.info("No documents indexed yet")

    st.markdown("---")

    # Settings
    st.markdown("### ⚙️ Settings")
    expert_mode = st.toggle(
        "Expert Mode", value=st.session_state.expert_mode,
        help="Expert: terse technical answers. Off: beginner-friendly explanations",
        key="expert_toggle"
    )
    st.session_state.expert_mode = expert_mode

    rerank_enabled = st.toggle(
        "Rerank Results (LLM)", value=st.session_state.get("rerank_enabled", False),
        help="Pull a larger candidate pool from hybrid search, then have the LLM "
             "reorder it by actual relevance before answering. More accurate, "
             "slightly slower — adds one extra LLM call per query.",
        key="rerank_toggle"
    )
    st.session_state.rerank_enabled = rerank_enabled

    if st.button("Clear Conversation"):
        st.session_state.conversation = []
        st.rerun()

    if st.button(
        "Generate Briefing",
        disabled=not st.session_state.indexed_docs
    ):
        with st.spinner("Generating knowledge briefing…"):
            try:
                from core.analysis import build_dependency_summary
                all_chunks = st.session_state.vector_store.get_all_chunks()
                st.session_state.briefing = build_dependency_summary(all_chunks, st.session_state.llm)
                st.success("Briefing ready!")
            except Exception as e:
                st.error(f"Briefing failed: {e}")


# ── main content ──────────────────────────────────────────────────────────────
_doc_count = len(st.session_state.indexed_docs)
_chunk_count = st.session_state.vector_store.count() if st.session_state.vector_store else 0
st.markdown(f"""
<div class="codex-header">
  <div class="codex-header-left">
    <span class="codex-logo">⬡</span>
    <div>
      <div class="codex-title">CODEX</div>
      <div class="codex-sub">Technical Documentation Intelligence System</div>
    </div>
  </div>
  <div class="codex-stat-strip">
    <div class="codex-stat-chip"><div class="n">{_doc_count}</div><div class="l">Docs</div></div>
    <div class="codex-stat-chip"><div class="n">{_chunk_count}</div><div class="l">Chunks</div></div>
    <div class="codex-stat-chip"><div class="n">70B</div><div class="l">Groq LLM</div></div>
  </div>
</div>
""", unsafe_allow_html=True)

if not st.session_state.indexed_docs:
    _features = [
        ("💬", "Chat", "Ask natural-language questions and get streamed answers grounded in your docs, with source citations."),
        ("⚡", "Impact Analysis", "Trace what breaks across your documentation when you change a field, endpoint, or component."),
        ("⚠️", "Contradictions", "Surface conflicting statements, version mismatches, and stale content across all sources."),
        ("📋", "Migration", "Turn a planned upgrade or change into a structured, ordered checklist."),
        ("🕸️", "Dependency Graph", "Visualize how components, services, and schemas reference each other."),
        ("🔬", "Embedding Space", "See how your document chunks cluster semantically in 2D, colored by source."),
    ]
    st.markdown('<div style="text-align:center;padding:12px 0 8px 0;">'
                '<div style="font-size:1.15rem;font-weight:700;color:var(--text);">Upload documents to get started</div>'
                '<div style="font-size:0.85rem;color:var(--text-dim);margin-top:4px;">'
                'Drop PDFs, Word docs, Markdown, or code into the sidebar — here\'s what CODEX can do once it\'s indexed them.'
                '</div></div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for i, (icon, title, desc) in enumerate(_features):
        with cols[i % 3]:
            st.markdown(
                f'<div class="codex-card" style="min-height:132px;">'
                f'<div style="font-size:1.6rem;margin-bottom:6px;">{icon}</div>'
                f'<div style="font-weight:700;color:var(--text);font-size:0.92rem;margin-bottom:4px;">{title}</div>'
                f'<div style="font-size:0.78rem;color:var(--text-dim);line-height:1.5;">{desc}</div>'
                f'</div>',
                unsafe_allow_html=True,
            )
    st.markdown("---")

tab_chat, tab_impact, tab_conflicts, tab_migration, tab_graph, tab_embed, tab_briefing = st.tabs([
    "💬 Chat", "⚡ Impact Analysis", "⚠️ Contradictions", "📋 Migration", "🕸️ Dependency Graph", "🔬 Embedding Space", "📊 Briefing"
])

# ── TAB: CHAT ─────────────────────────────────────────────────────────────────
with tab_chat:
    if not st.session_state.indexed_docs:
        st.info("Upload documents using the sidebar to begin.")
    else:
        for msg in st.session_state.conversation:
            if msg["role"] == "user":
                st.markdown(
                    f'<div class="chat-row user"><div class="chat-avatar user">👤</div>'
                    f'<div class="user-msg">{msg["content"]}</div></div>',
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f'<div class="chat-row"><div class="chat-avatar assistant">⬡</div>'
                    f'<div class="assistant-msg">{msg["content"]}</div></div>',
                    unsafe_allow_html=True,
                )
                if msg.get("sources"):
                    src_html = "".join(f'<span class="source-badge">📄 {s}</span>' for s in msg["sources"])
                    st.markdown(f'<div class="chunk-ref">Sources: {src_html}</div>', unsafe_allow_html=True)

        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("📖 Summarize all docs", key="qa_summarize"):
                st.session_state["_prefill"] = "Give me a high-level summary of all the indexed documents and how they relate to each other."
        with col2:
            if st.button("🔗 Show dependencies", key="qa_deps"):
                st.session_state["_prefill"] = "What are the main components and dependencies across these documents?"
        with col3:
            if st.button("⚠️ Find risks", key="qa_risks"):
                st.session_state["_prefill"] = "What are the most critical risks or issues I should be aware of across these documents?"

        prefill = st.session_state.pop("_prefill", "")
        question = st.chat_input("Ask anything about your documents…", key="chat_input")
        if prefill and not question:
            question = prefill

        if question:
            st.session_state.conversation.append({"role": "user", "content": question})
            st.markdown(
                f'<div class="chat-row user"><div class="chat-avatar user">👤</div>'
                f'<div class="user-msg">{question}</div></div>',
                unsafe_allow_html=True,
            )

            with st.spinner("Searching and reasoning…"):
                try:
                    from core.analysis import stream_answer
                    chunks = retrieve(question, top_k=8)
                    response_container = st.empty()
                    full_response = ""
                    with response_container.container():
                        stream_placeholder = st.empty()
                        for token in stream_answer(
                            question, chunks, st.session_state.llm,
                            conversation_history=st.session_state.conversation,
                            expert_mode=st.session_state.expert_mode
                        ):
                            full_response += token
                            stream_placeholder.markdown(
                                f'<div class="chat-row"><div class="chat-avatar assistant">⬡</div>'
                                f'<div class="assistant-msg">{full_response}<span class="cursor-blink"></span></div></div>',
                                unsafe_allow_html=True
                            )
                        stream_placeholder.markdown(
                            f'<div class="chat-row"><div class="chat-avatar assistant">⬡</div>'
                            f'<div class="assistant-msg">{full_response}</div></div>',
                            unsafe_allow_html=True
                        )

                    # de-dupe sources, keep the highest RRF confidence per source
                    best_by_source: dict[str, float] = {}
                    for c in chunks:
                        src = c.get("metadata", {}).get("source", "")
                        score = c.get("rrf_score", 0.0)
                        if src and score > best_by_source.get(src, -1):
                            best_by_source[src] = score
                    sources = list(best_by_source.keys())
                    st.session_state.conversation.append({
                        "role": "assistant", "content": full_response, "sources": sources,
                    })
                    max_score = max(best_by_source.values()) if best_by_source else 1.0
                    src_html = "".join(
                        f'<span class="source-badge">📄 {s}'
                        f'<span class="score-badge">{int(100 * best_by_source[s] / max_score) if max_score else 0}%</span></span>'
                        for s in sources
                    )
                    st.markdown(f'<div class="chunk-ref">Sources: {src_html}</div>', unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Error: {e}")
                    logger.exception("Chat error")


# ── TAB: IMPACT ANALYSIS ─────────────────────────────────────────────────────
with tab_impact:
    st.markdown("### ⚡ Breaking-Change Impact Analysis")
    st.markdown("Describe a field, endpoint, or component you want to change. CODEX traces its references across all documents.")

    change_target = st.text_input(
        "What are you changing?",
        placeholder="e.g. user_id field, /auth/token endpoint, database schema v2",
    )
    if st.button("Analyze Impact", type="primary") and change_target:
        with st.spinner("Tracing dependencies across documents…"):
            try:
                from core.analysis import analyze_impact
                chunks = retrieve(change_target, top_k=15)
                result = analyze_impact(change_target, chunks, st.session_state.llm)
                st.markdown(f'<div class="analysis-box">{result}</div>', unsafe_allow_html=True)
                sources = list({c.get("metadata", {}).get("source", "") for c in chunks})
                src_html = "".join(f'<span class="source-badge">{s}</span>' for s in sources)
                st.markdown(f'<div class="chunk-ref">Searched across: {src_html}</div>', unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Impact analysis failed: {e}")


# ── TAB: CONTRADICTIONS ───────────────────────────────────────────────────────
with tab_conflicts:
    st.markdown("### ⚠️ Contradiction & Staleness Detection")
    st.markdown("CODEX scans across all documents for conflicting information, version mismatches, and stale content.")

    topic_filter = st.text_input(
        "Focus on a specific topic (optional)",
        placeholder="e.g. authentication, rate limiting, deployment config",
    )
    if st.button("Scan for Contradictions", type="primary"):
        with st.spinner("Scanning all documents for contradictions…"):
            try:
                from core.analysis import detect_contradictions
                query = topic_filter if topic_filter else "version configuration authentication behavior requirements"
                chunks = retrieve(query, top_k=20)
                result = detect_contradictions(chunks, st.session_state.llm)
                st.markdown(f'<div class="analysis-box">{result}</div>', unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Contradiction scan failed: {e}")


# ── TAB: MIGRATION ────────────────────────────────────────────────────────────
with tab_migration:
    st.markdown("### 📋 Migration Checklist Generator")
    st.markdown("Describe an upgrade or change you're planning. CODEX generates a structured checklist from your docs.")

    migration_desc = st.text_area(
        "Describe the migration or change",
        placeholder="e.g. Upgrading from PostgreSQL 14 to 16\nMigrating REST endpoints to GraphQL",
        height=100,
    )
    if st.button("Generate Checklist", type="primary"):
        if migration_desc:
            with st.spinner("Building migration checklist from your documentation…"):
                try:
                    from core.analysis import generate_migration_checklist
                    chunks = retrieve(migration_desc, top_k=15)
                    result = generate_migration_checklist(migration_desc, chunks, st.session_state.llm)
                    st.markdown(f'<div class="analysis-box">{result}</div>', unsafe_allow_html=True)
                except Exception as e:
                    st.error(f"Checklist generation failed: {e}")
        else:
            st.warning("Please describe the migration first.")


# ── TAB: DEPENDENCY GRAPH ─────────────────────────────────────────────────────
with tab_graph:
    st.markdown("### 🕸️ Dependency Graph")
    st.markdown("Visual map of components and relationships extracted from your documentation.")

    if not st.session_state.indexed_docs:
        st.info("Index documents to generate a dependency graph.")
    else:
        if st.button("Build Dependency Graph", type="primary"):
            with st.spinner("Extracting entities and relationships…"):
                try:
                    from core.graph import extract_graph
                    all_chunks = st.session_state.vector_store.get_all_chunks()
                    graph = extract_graph(all_chunks, st.session_state.llm)
                    st.session_state["dep_graph"] = graph
                except Exception as e:
                    st.error(f"Graph extraction failed: {e}")

        if "dep_graph" in st.session_state and st.session_state["dep_graph"]:
            graph = st.session_state["dep_graph"]
            nodes = graph.get("nodes", [])
            edges = graph.get("edges", [])
            st.markdown(f"**{len(nodes)} components · {len(edges)} relationships**")

            graph_json = json.dumps(graph)
            d3_source = Path(__file__).parent.joinpath("vendor", "d3.min.js").read_text(encoding="utf-8")
            graph_html = f"""
<!DOCTYPE html><html><head>
<script>{d3_source}</script>
<style>
  body {{ margin:0; background:#0d1117; font-family:'Segoe UI',sans-serif; }}
  svg {{ width:100%; height:500px; }}
  .node circle {{ stroke-width:2; cursor:pointer; }}
  .node text {{ font-size:11px; fill:#e6edf3; pointer-events:none; }}
  .link {{ stroke-opacity:0.5; }}
  .link-label {{ font-size:9px; fill:#6e7681; }}
  .tooltip {{ position:absolute; background:#161b22; border:1px solid #30363d; border-radius:6px; padding:8px 12px; font-size:12px; color:#e6edf3; pointer-events:none; opacity:0; transition:opacity 0.2s; }}
</style></head><body>
<div class="tooltip" id="tooltip"></div>
<svg id="graph"></svg>
<script>
const graph = {graph_json};
// core/graph.py emits edges as {{from, to, label}}, but d3.forceLink's default
// accessors read link.source / link.target. Without this remap, forceLink()
// throws "missing: undefined" as soon as the simulation is created (before
// anything is appended to the SVG), which is why the panel rendered blank.
const edges = graph.edges.map(e => ({{...e, source: e.from, target: e.to}}));
const typeColors = {{ service:"#58a6ff",api:"#3fb950",schema:"#d2a8ff",config:"#ffa657",doc:"#79c0ff",other:"#8b949e" }};
const width=800,height=500;
const svg=d3.select("#graph").attr("viewBox",[0,0,width,height]);
svg.append("defs").append("marker").attr("id","arrow").attr("viewBox","0 -5 10 10").attr("refX",22).attr("refY",0).attr("markerWidth",6).attr("markerHeight",6).attr("orient","auto").append("path").attr("d","M0,-5L10,0L0,5").attr("fill","#444");
const simulation=d3.forceSimulation(graph.nodes).force("link",d3.forceLink(edges).id(d=>d.id).distance(100)).force("charge",d3.forceManyBody().strength(-200)).force("center",d3.forceCenter(width/2,height/2)).force("collision",d3.forceCollide(30));
const link=svg.append("g").selectAll("line").data(edges).join("line").attr("class","link").attr("stroke","#30363d").attr("stroke-width",1.5).attr("marker-end","url(#arrow)");
const linkLabel=svg.append("g").selectAll("text").data(edges).join("text").attr("class","link-label").text(d=>d.label||"");
const node=svg.append("g").selectAll("g").data(graph.nodes).join("g").attr("class","node").call(d3.drag().on("start",(e,d)=>{{if(!e.active)simulation.alphaTarget(0.3).restart();d.fx=d.x;d.fy=d.y;}}).on("drag",(e,d)=>{{d.fx=e.x;d.fy=e.y;}}).on("end",(e,d)=>{{if(!e.active)simulation.alphaTarget(0);d.fx=null;d.fy=null;}}));
node.append("circle").attr("r",14).attr("fill",d=>typeColors[d.type]||typeColors.other).attr("fill-opacity",0.2).attr("stroke",d=>typeColors[d.type]||typeColors.other);
node.append("text").attr("dy",28).attr("text-anchor","middle").text(d=>d.label.length>16?d.label.slice(0,14)+"…":d.label);
const tooltip=document.getElementById("tooltip");
node.on("mouseover",(e,d)=>{{tooltip.style.opacity=1;tooltip.style.left=(e.pageX+10)+"px";tooltip.style.top=(e.pageY-10)+"px";tooltip.innerHTML=`<b>${{d.label}}</b><br>Type: ${{d.type}}<br>Source: ${{d.source||"?"}}`;}} ).on("mouseout",()=>{{tooltip.style.opacity=0;}});
simulation.on("tick",()=>{{link.attr("x1",d=>d.source.x).attr("y1",d=>d.source.y).attr("x2",d=>d.target.x).attr("y2",d=>d.target.y);linkLabel.attr("x",d=>(d.source.x+d.target.x)/2).attr("y",d=>(d.source.y+d.target.y)/2);node.attr("transform",d=>`translate(${{d.x}},${{d.y}})`); }});
</script></body></html>"""
            st.components.v1.html(graph_html, height=520, scrolling=False)
            with st.expander("Raw Graph Data"):
                st.json(graph)


# ── TAB: EMBEDDING SPACE ──────────────────────────────────────────────────────
with tab_embed:
    st.markdown("### 🔬 Embedding Space")
    st.markdown("A 2D projection (PCA) of every chunk's embedding vector, colored by source document. Chunks that sit close together are semantically similar.")

    if not st.session_state.indexed_docs:
        st.info("Index documents to visualize the embedding space.")
    else:
        if st.button("Build Visualization", type="primary", key="build_embed_viz"):
            with st.spinner("Reducing embedding dimensions and plotting…"):
                try:
                    import numpy as np
                    import plotly.express as px
                    from sklearn.decomposition import PCA

                    data = st.session_state.vector_store.get_all_with_embeddings()
                    if len(data) < 3:
                        st.warning("Need at least 3 indexed chunks to build a meaningful projection.")
                    else:
                        vectors = np.array([d["embedding"] for d in data])
                        sources = [d["metadata"].get("source", "unknown") for d in data]
                        previews = [d["text"][:120].replace("\n", " ") + "…" for d in data]

                        n_components = 3 if len(data) >= 30 else 2
                        coords = PCA(n_components=n_components, random_state=42).fit_transform(vectors)

                        import pandas as pd
                        df = pd.DataFrame(coords, columns=[f"PC{i+1}" for i in range(n_components)])
                        df["source"] = sources
                        df["preview"] = previews

                        plot_kwargs = dict(
                            color="source", hover_data={"preview": True, "source": True},
                            color_discrete_sequence=px.colors.qualitative.Set2,
                        )
                        if n_components == 3:
                            fig = px.scatter_3d(df, x="PC1", y="PC2", z="PC3", **plot_kwargs)
                        else:
                            fig = px.scatter(df, x="PC1", y="PC2", **plot_kwargs)

                        fig.update_traces(marker=dict(size=5, opacity=0.85, line=dict(width=0)))
                        fig.update_layout(
                            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                            font=dict(color="#e6edf3", family="Inter"),
                            legend=dict(bgcolor="rgba(0,0,0,0)"),
                            margin=dict(l=0, r=0, t=10, b=0), height=520,
                        )
                        for axis in ("xaxis", "yaxis"):
                            fig.update_layout(**{axis: dict(gridcolor="#232c3a", zerolinecolor="#232c3a")})
                        st.session_state["embed_fig"] = fig
                        st.session_state["embed_stats"] = (len(data), len(set(sources)), n_components)
                except Exception as e:
                    st.error(f"Visualization failed: {e}")
                    logger.exception("Embedding viz error")

        if st.session_state.get("embed_fig") is not None:
            n_chunks, n_sources, n_dims = st.session_state["embed_stats"]
            st.markdown(
                f'<div class="chunk-ref">{n_chunks} chunks · {n_sources} sources · projected to {n_dims}D via PCA</div>',
                unsafe_allow_html=True,
            )
            st.plotly_chart(st.session_state["embed_fig"], use_container_width=True)


# ── TAB: BRIEFING ─────────────────────────────────────────────────────────────
with tab_briefing:
    st.markdown("### 📊 Knowledge Briefing")
    st.markdown("Auto-generated overview of all indexed documentation. Generate via the sidebar button.")

    if st.session_state.briefing:
        st.markdown(f'<div class="analysis-box">{st.session_state.briefing}</div>', unsafe_allow_html=True)
        st.download_button(
            "Download Briefing (TXT)", data=st.session_state.briefing,
            file_name="codex_briefing.txt", mime="text/plain",
        )
    else:
        st.info("Click **Generate Briefing** in the sidebar to create a knowledge briefing from your indexed documents.")

    st.markdown("---")
    st.markdown("### 📈 Index Statistics")
    _count = st.session_state.vector_store.count() if st.session_state.vector_store else 0
    col1, col2, col3 = st.columns(3)
    for col, num, label in (
        (col1, len(st.session_state.indexed_docs), "Documents"),
        (col2, _count, "Total Chunks"),
        (col3, len(st.session_state.active_sources), "Active Sources"),
    ):
        with col:
            st.markdown(
                f'<div class="stat-card"><div class="num">{num}</div><div class="label">{label}</div></div>',
                unsafe_allow_html=True,
            )
