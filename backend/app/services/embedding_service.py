"""
GenomeLens AI — Embedding service wrapper.
Single public function: generate_embedding(sequence) -> list | None
Delegates to dnabert_service; validates output dimension.
"""
from typing import Optional
from app.services.dnabert_service import generate_embedding as _dnabert_embed, EMBEDDING_DIM
from app.core.logging import get_logger

logger = get_logger(__name__)


def generate_embedding(sequence: str) -> Optional[list]:
    """
    Generate a validated 768-dim embedding for a DNA sequence.
    Returns None if DNABERT-2 is unavailable.
    Raises ValueError if dimension is unexpected (should never happen in practice).
    """
    emb = _dnabert_embed(sequence)
    if emb is None:
        return None

    if len(emb) != EMBEDDING_DIM:
        raise ValueError(
            f"Unexpected embedding dimension {len(emb)}, expected {EMBEDDING_DIM}."
        )
    return emb
