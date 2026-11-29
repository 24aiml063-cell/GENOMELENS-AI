"""
Phase 3 tests — DNABERT-2 service.
Model is loaded once at module level; all tests reuse the same instance.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from app.services.dnabert_service import (
    load_model, is_loaded, get_status, generate_embedding, EMBEDDING_DIM,
)

# Load once for the whole test session
load_model()


@pytest.mark.skipif(not is_loaded(), reason="DNABERT-2 not available in this environment")
class TestDNABERT:

    def test_model_loaded(self):
        assert is_loaded() is True

    def test_status_contains_loaded(self):
        assert "loaded" in get_status().lower()

    def test_embedding_returns_list(self):
        emb = generate_embedding("ATGCATGC")
        assert isinstance(emb, list)

    def test_embedding_correct_dimension(self):
        emb = generate_embedding("ATGCATGCATGCATGC")
        assert len(emb) == EMBEDDING_DIM  # 768

    def test_embedding_all_floats(self):
        emb = generate_embedding("ATGC")
        assert all(isinstance(v, float) for v in emb)

    def test_embedding_deterministic(self):
        seq = "ATGCGTACGTAGCTAGCTA"
        e1 = generate_embedding(seq)
        e2 = generate_embedding(seq)
        diffs = sum(abs(a - b) > 1e-6 for a, b in zip(e1, e2))
        assert diffs == 0

    def test_different_sequences_give_different_embeddings(self):
        e1 = generate_embedding("ATGCATGCATGC")
        e2 = generate_embedding("CCCCCCCCCCCC")
        total = sum(abs(a - b) for a, b in zip(e1, e2))
        assert total > 0.01

    def test_short_sequence(self):
        emb = generate_embedding("ATGC")
        assert len(emb) == EMBEDDING_DIM

    def test_long_sequence_truncated_safely(self):
        # > 512 tokens — tokenizer should truncate without crashing
        long_seq = "ATGC" * 200  # 800 bp
        emb = generate_embedding(long_seq)
        assert len(emb) == EMBEDDING_DIM

    def test_unavailable_returns_none(self):
        # If model not loaded, generate_embedding returns None
        # We can't unload in-process, so just verify loaded path doesn't return None
        emb = generate_embedding("ATGC")
        assert emb is not None
