"""Build the FAISS index. Run once: python rag/build_index.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rag.document_store import build_index
r = build_index(force=False)
print(f"chunks={len(r['chunks'])}  docs={len(set(c['doc_id'] for c in r['chunks']))}  hash={r['hash']}")
