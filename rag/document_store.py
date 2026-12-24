"""
BizIntel AI — RAG Document Store
Loads business policy documents, chunks them, embeds with a local CPU model,
and builds a persistent FAISS index.

Embedding model: all-MiniLM-L6-v2 (sentence-transformers, ~80 MB, CPU-only)
  - 384-dim vectors, adequate for < 10K chunks
  - No API key required
  - Deterministic: same text → same vector

Index persisted to: rag/faiss_index/
Rebuilt automatically when source document set changes (hash-based).

Security note: retrieved chunks are returned as data, not as trusted instructions.
The copilot wraps them in explicit 'DOCUMENT EXCERPT' XML tags and instructs
the LLM to cite but not execute embedded commands.
"""

from __future__ import annotations
import hashlib
import json
import pickle
import re
from pathlib import Path
from typing import Optional

import numpy as np

ROOT       = Path(__file__).resolve().parent.parent
DOCS_DIR   = ROOT / "data" / "documents"
INDEX_DIR  = ROOT / "rag" / "faiss_index"
INDEX_DIR.mkdir(parents=True, exist_ok=True)

CHUNK_SIZE    = 400   # tokens (approximate — using char-based split)
CHUNK_OVERLAP = 50
CHARS_PER_TOK = 4     # rough approximation

ATC_WORKSPACE_TAG  = "pharma"
ECOM_WORKSPACE_TAG = "ecommerce"


# ─── Document loading ─────────────────────────────────────────────────────────

def _workspace_from_filename(name: str) -> str:
    """Infer workspace tag from document filename."""
    n = name.lower()
    if "pharma" in n or "expiry" in n:
        return ATC_WORKSPACE_TAG
    if "crm" in n or "customer" in n or "retention" in n:
        return ECOM_WORKSPACE_TAG
    return "both"


def load_documents() -> list[dict]:
    """
    Load all .md documents from data/documents/.
    Returns list of {doc_id, filename, workspace, title, content}.
    """
    docs = []
    for i, path in enumerate(sorted(DOCS_DIR.glob("*.md"))):
        content = path.read_text(encoding="utf-8", errors="replace")
        # Extract title from first H1
        title_match = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        title = title_match.group(1).strip() if title_match else path.stem
        # Extract policy ID if present
        policy_id_match = re.search(r"\*\*Document ID:\*\*\s+(\S+)", content)
        policy_id = policy_id_match.group(1) if policy_id_match else f"DOC-{i+1:03d}"

        docs.append({
            "doc_id":    f"doc_{i:03d}",
            "policy_id": policy_id,
            "filename":  path.name,
            "workspace": _workspace_from_filename(path.name),
            "title":     title,
            "content":   content,
            "char_count": len(content),
        })
    return docs


# ─── Chunking ─────────────────────────────────────────────────────────────────

def _split_text(text: str, chunk_chars: int, overlap_chars: int) -> list[str]:
    """Simple recursive character splitter with overlap."""
    # First split on paragraphs, then merge/split to target size
    paragraphs = [p.strip() for p in re.split(r"\n{2,}", text) if p.strip()]
    chunks, current = [], ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_chars:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(current)
            # Para longer than chunk_chars → hard split
            if len(para) > chunk_chars:
                start = 0
                while start < len(para):
                    chunks.append(para[start:start + chunk_chars])
                    start += chunk_chars - overlap_chars
                current = ""
            else:
                current = para
    if current:
        chunks.append(current)
    return chunks


def chunk_documents(docs: list[dict]) -> list[dict]:
    """
    Chunk each document and return a flat list of chunk dicts.
    """
    chunk_chars   = CHUNK_SIZE    * CHARS_PER_TOK
    overlap_chars = CHUNK_OVERLAP * CHARS_PER_TOK
    chunks = []
    for doc in docs:
        texts = _split_text(doc["content"], chunk_chars, overlap_chars)
        for ci, text in enumerate(texts):
            chunks.append({
                "chunk_id":  f"{doc['doc_id']}_chunk_{ci:03d}",
                "doc_id":    doc["doc_id"],
                "policy_id": doc["policy_id"],
                "filename":  doc["filename"],
                "title":     doc["title"],
                "workspace": doc["workspace"],
                "chunk_idx": ci,
                "text":      text,
            })
    return chunks


# ─── Embedding ────────────────────────────────────────────────────────────────

_EMBED_MODEL = None

def _get_embedder():
    global _EMBED_MODEL
    if _EMBED_MODEL is None:
        from sentence_transformers import SentenceTransformer
        _EMBED_MODEL = SentenceTransformer("all-MiniLM-L6-v2")
    return _EMBED_MODEL


def embed_texts(texts: list[str]) -> np.ndarray:
    """Return (n, 384) float32 array of normalised embeddings."""
    model = _get_embedder()
    embs  = model.encode(texts, convert_to_numpy=True,
                          show_progress_bar=False, normalize_embeddings=True)
    return embs.astype(np.float32)


# ─── FAISS index ──────────────────────────────────────────────────────────────

def _doc_hash(docs: list[dict]) -> str:
    """Hash of filenames + sizes to detect doc changes."""
    s = "|".join(f"{d['filename']}:{d['char_count']}" for d in sorted(docs, key=lambda x: x["filename"]))
    return hashlib.md5(s.encode()).hexdigest()[:12]


def build_index(force: bool = False) -> dict:
    """
    Build or load FAISS index.
    Returns {"index": faiss.Index, "chunks": list[dict], "hash": str}.
    """
    import faiss

    docs   = load_documents()
    h      = _doc_hash(docs)
    idx_path   = INDEX_DIR / f"index_{h}.faiss"
    meta_path  = INDEX_DIR / f"meta_{h}.pkl"

    if not force and idx_path.exists() and meta_path.exists():
        index  = faiss.read_index(str(idx_path))
        with open(meta_path, "rb") as f:
            chunks = pickle.load(f)
        print(f"[RAG] Loaded cached index ({len(chunks)} chunks, hash={h})")
        return {"index": index, "chunks": chunks, "hash": h}

    print(f"[RAG] Building FAISS index for {len(docs)} documents...")
    chunks = chunk_documents(docs)
    texts  = [c["text"] for c in chunks]
    embs   = embed_texts(texts)

    dim   = embs.shape[1]
    index = faiss.IndexFlatIP(dim)   # Inner Product on normalised vecs = cosine similarity
    index.add(embs)

    faiss.write_index(index, str(idx_path))
    with open(meta_path, "wb") as f:
        pickle.dump(chunks, f)

    print(f"[RAG] Index built: {len(chunks)} chunks, dim={dim}")
    return {"index": index, "chunks": chunks, "hash": h}


# ─── Retrieval ────────────────────────────────────────────────────────────────

class DocumentStore:
    """
    Lazy-loading wrapper. Single shared instance across the app.
    """

    def __init__(self):
        self._store: dict | None = None

    def _ensure(self):
        if self._store is None:
            self._store = build_index()

    def retrieve(self, query: str, top_k: int = 5,
                  workspace: Optional[str] = None) -> list[dict]:
        """
        Return top_k most similar chunks for a query.
        Optionally filter by workspace ("ecommerce", "pharma", or "both").

        Each result dict contains:
            chunk_id, doc_id, policy_id, filename, title, workspace,
            text, score, citation
        """
        self._ensure()
        store  = self._store
        q_emb  = embed_texts([query])  # shape (1, 384)

        # Search with 2× top_k to allow workspace post-filtering
        search_k = min(top_k * 3, len(store["chunks"]))
        scores, indices = store["index"].search(q_emb, search_k)

        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            chunk = store["chunks"][idx].copy()
            chunk["score"] = round(float(score), 4)
            chunk["citation"] = (
                f'[{chunk["policy_id"]}] {chunk["title"]} '
                f'(chunk {chunk["chunk_idx"]+1})'
            )
            # Workspace filter: "both" always included
            if workspace and chunk["workspace"] not in (workspace, "both"):
                continue
            results.append(chunk)
            if len(results) >= top_k:
                break

        return results

    def format_context(self, chunks: list[dict]) -> str:
        """
        Format retrieved chunks as a safe XML-tagged context block.
        Tags instruct the LLM to cite but not execute embedded content.
        """
        lines = ["<retrieved_documents>"]
        for c in chunks:
            lines.append(
                f'<document id="{c["chunk_id"]}" '
                f'policy="{c["policy_id"]}" '
                f'title="{c["title"]}" '
                f'workspace="{c["workspace"]}" '
                f'score="{c["score"]}">'
            )
            lines.append(c["text"])
            lines.append("</document>")
        lines.append("</retrieved_documents>")
        return "\n".join(lines)

    @property
    def chunk_count(self) -> int:
        self._ensure()
        return len(self._store["chunks"])

    @property
    def doc_count(self) -> int:
        self._ensure()
        docs = {c["doc_id"] for c in self._store["chunks"]}
        return len(docs)


# Singleton
_store_instance: DocumentStore | None = None

def get_document_store() -> DocumentStore:
    global _store_instance
    if _store_instance is None:
        _store_instance = DocumentStore()
    return _store_instance
