"""
CODEX Document Parser
Handles PDF, DOCX, Markdown, plain text, and code files.
Returns structured chunks with metadata for downstream embedding.
"""

from __future__ import annotations
import re
import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class Chunk:
    text: str
    source: str          # filename
    chunk_id: str        # stable hash
    doc_type: str        # pdf / docx / markdown / text / code
    section: str = ""    # heading or section label
    page: Optional[int] = None
    char_start: int = 0
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.chunk_id:
            self.chunk_id = hashlib.md5(
                f"{self.source}:{self.char_start}:{self.text[:60]}".encode()
            ).hexdigest()


# ── helpers ───────────────────────────────────────────────────────────────────

def _chunk_text(text: str, size: int = 800, overlap: int = 150) -> list[tuple[int, str]]:
    """Split text into overlapping windows. Returns (char_start, chunk_text) pairs."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        # Try to break on sentence boundary
        if end < len(text):
            boundary = max(
                text.rfind(". ", start, end),
                text.rfind("\n", start, end),
            )
            if boundary > start + size // 2:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append((start, chunk))
        start = end - overlap if end < len(text) else end
    return chunks


def _make_id(source: str, start: int, text: str) -> str:
    return hashlib.md5(f"{source}:{start}:{text[:40]}".encode()).hexdigest()


# ── parsers ───────────────────────────────────────────────────────────────────

def parse_pdf(path: Path) -> list[Chunk]:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    chunks = []
    for page_num, page in enumerate(reader.pages, 1):
        text = page.extract_text() or ""
        if not text.strip():
            continue
        for start, chunk_text in _chunk_text(text):
            chunks.append(Chunk(
                text=chunk_text,
                source=path.name,
                chunk_id=_make_id(path.name, (page_num * 10000) + start, chunk_text),
                doc_type="pdf",
                page=page_num,
                char_start=start,
            ))
    return chunks


def parse_docx(path: Path) -> list[Chunk]:
    from docx import Document
    doc = Document(str(path))
    current_section = ""
    full_text_parts: list[tuple[str, str]] = []  # (section, para_text)

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        if para.style.name.startswith("Heading"):
            current_section = text
        else:
            full_text_parts.append((current_section, text))

    # Group paragraphs into chunks
    chunks = []
    buffer = []
    buffer_section = ""
    buffer_len = 0

    for section, text in full_text_parts:
        if buffer_len + len(text) > 800 and buffer:
            combined = " ".join(buffer)
            chunks.append(Chunk(
                text=combined,
                source=path.name,
                chunk_id=_make_id(path.name, len(chunks), combined),
                doc_type="docx",
                section=buffer_section,
            ))
            # overlap: keep last paragraph
            buffer = [text]
            buffer_section = section
            buffer_len = len(text)
        else:
            buffer.append(text)
            buffer_section = buffer_section or section
            buffer_len += len(text)

    if buffer:
        combined = " ".join(buffer)
        chunks.append(Chunk(
            text=combined,
            source=path.name,
            chunk_id=_make_id(path.name, len(chunks), combined),
            doc_type="docx",
            section=buffer_section,
        ))
    return chunks


def parse_markdown(path: Path) -> list[Chunk]:
    text = path.read_text(encoding="utf-8", errors="replace")
    # Split on headings
    sections = re.split(r"(#{1,6}\s+.+)", text)
    chunks = []
    current_heading = ""

    for part in sections:
        if re.match(r"#{1,6}\s+", part):
            current_heading = part.strip().lstrip("#").strip()
            continue
        part = part.strip()
        if not part:
            continue
        for start, chunk_text in _chunk_text(part):
            chunks.append(Chunk(
                text=chunk_text,
                source=path.name,
                chunk_id=_make_id(path.name, start, chunk_text),
                doc_type="markdown",
                section=current_heading,
                char_start=start,
            ))
    return chunks


def parse_text(path: Path, doc_type: str = "text") -> list[Chunk]:
    text = path.read_text(encoding="utf-8", errors="replace")
    chunks = []
    for start, chunk_text in _chunk_text(text):
        chunks.append(Chunk(
            text=chunk_text,
            source=path.name,
            chunk_id=_make_id(path.name, start, chunk_text),
            doc_type=doc_type,
            char_start=start,
        ))
    return chunks


# ── extension router ──────────────────────────────────────────────────────────

CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".java", ".go", ".rs", ".c", ".cpp", ".h",
    ".cs", ".rb", ".php", ".swift", ".kt", ".sh", ".yaml", ".yml",
    ".json", ".toml", ".ini", ".cfg", ".env",
}


def parse_file(path: Path) -> list[Chunk]:
    """Route a file to the correct parser based on extension."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        return parse_pdf(path)
    elif ext in (".docx", ".doc"):
        return parse_docx(path)
    elif ext in (".md", ".mdx", ".rst"):
        return parse_markdown(path)
    elif ext in CODE_EXTENSIONS:
        return parse_text(path, doc_type="code")
    else:
        return parse_text(path, doc_type="text")


def parse_uploaded_bytes(filename: str, data: bytes) -> list[Chunk]:
    """Parse from in-memory bytes (Streamlit uploader output)."""
    import tempfile, os
    suffix = Path(filename).suffix
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
        f.write(data)
        tmp_path = Path(f.name)
    try:
        chunks = parse_file(tmp_path)
        # Fix source name back to original filename
        for c in chunks:
            c.source = filename
        return chunks
    finally:
        os.unlink(tmp_path)
