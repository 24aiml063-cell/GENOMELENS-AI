"""
GenomeLens AI — FAISS similarity search service.

Architecture:
  Reference embeddings (from NCBI RefSeq via DNABERT-2) → FAISS IndexFlatIP
  (Inner Product on L2-normalised vectors = cosine similarity)

Index files:
  FAISS_INDEX_PATH    — binary FAISS index
  FAISS_METADATA_PATH — JSON list of {sequence_id, annotation, ...}

Operating modes:
  Index present  → real cosine-similarity search
  Index absent   → returns empty list (graceful degradation)

DISCLAIMER: similarity score reflects numerical closeness in embedding space.
            It does NOT imply biological equivalence.
"""
import json
import os
import time
from typing import Optional

import numpy as np

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_index = None
_metadata: list = []       # list of dicts, one per reference sequence
_index_loaded: bool = False
EMBEDDING_DIM = 768


# ─────────────────────────────────────────────
# Lifecycle
# ─────────────────────────────────────────────

def load_index() -> None:
    """Load FAISS index + metadata from configured paths. Safe if absent."""
    global _index, _metadata, _index_loaded

    idx_path  = settings.FAISS_INDEX_PATH
    meta_path = settings.FAISS_METADATA_PATH

    if not os.path.exists(idx_path):
        logger.info("FAISS index not found at %s — not loaded.", idx_path)
        return

    try:
        import faiss
        t0 = time.time()
        _index = faiss.read_index(idx_path)

        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                _metadata = json.load(f)
        else:
            _metadata = [{"sequence_id": f"REF{i:05d}"} for i in range(_index.ntotal)]

        _index_loaded = True
        logger.info(
            "FAISS index loaded in %.2fs — %d vectors, %d metadata records",
            time.time() - t0, _index.ntotal, len(_metadata),
        )
    except Exception as exc:
        logger.warning("FAISS index load failed: %s", exc)


def is_loaded() -> bool:
    return _index_loaded


# ─────────────────────────────────────────────
# Index construction (run once offline)
# ─────────────────────────────────────────────

def build_index(embeddings: list[list[float]], metadata: list[dict]) -> None:
    """
    Build and persist a FAISS IndexFlatIP from a list of 768-dim embeddings.
    Vectors are L2-normalised before insertion → inner product = cosine similarity.

    Args:
        embeddings : list of 768-dim float lists
        metadata   : parallel list of dicts (sequence_id, annotation, ...)
    """
    import faiss

    if len(embeddings) != len(metadata):
        raise ValueError("embeddings and metadata must have equal length.")

    X = np.array(embeddings, dtype=np.float32)
    faiss.normalize_L2(X)                          # in-place normalisation

    index = faiss.IndexFlatIP(EMBEDDING_DIM)       # cosine via inner product
    index.add(X)

    idx_path  = settings.FAISS_INDEX_PATH
    meta_path = settings.FAISS_METADATA_PATH

    os.makedirs(os.path.dirname(idx_path),  exist_ok=True)
    os.makedirs(os.path.dirname(meta_path), exist_ok=True)

    faiss.write_index(index, idx_path)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)

    logger.info("FAISS index built — %d vectors → %s", index.ntotal, idx_path)


# ─────────────────────────────────────────────
# Inference
# ─────────────────────────────────────────────

def search(embedding: list[float], top_k: Optional[int] = None) -> list[dict]:
    """
    Find top_k nearest reference sequences for a query embedding.

    Returns list of dicts matching SimilarityHit schema:
      {rank, sequence_id, similarity_score, annotation, metadata}

    similarity_score is cosine similarity in [−1, 1].
    Score ≈ 1.0 means the query and reference embeddings are very close.
    This does NOT imply biological equivalence.
    """
    if not _index_loaded or _index is None:
        return []

    import faiss

    k = min(top_k or settings.TOP_K, _index.ntotal)
    if k == 0:
        return []

    q = np.array(embedding, dtype=np.float32).reshape(1, -1)
    faiss.normalize_L2(q)                     # must normalise query too

    scores, indices = _index.search(q, k)     # shapes (1, k)

    results = []
    for rank, (idx, score) in enumerate(zip(indices[0], scores[0]), start=1):
        if idx < 0:                           # FAISS returns −1 for empty slots
            continue
        meta = _metadata[idx] if idx < len(_metadata) else {}
        results.append({
            "rank": rank,
            "sequence_id": meta.get("sequence_id", f"REF{idx:05d}"),
            "similarity_score": round(float(score), 6),
            "annotation": meta.get("annotation"),
            "metadata": {k: v for k, v in meta.items()
                         if k not in ("sequence_id", "annotation")},
        })

    return results
