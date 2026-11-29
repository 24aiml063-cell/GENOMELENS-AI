"""
Phase 5 tests — FAISS service.
Tests use a synthetic in-memory index — no real data required.
"""
import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import numpy as np
import faiss


FAKE_DIM = 768
N_REF    = 20


def _make_index_files(tmp_dir: str):
    """Create a small synthetic FAISS index and metadata file."""
    rng = np.random.default_rng(42)
    vecs = rng.random((N_REF, FAKE_DIM)).astype(np.float32)
    faiss.normalize_L2(vecs)

    idx = faiss.IndexFlatIP(FAKE_DIM)
    idx.add(vecs)

    idx_path  = os.path.join(tmp_dir, "index.faiss")
    meta_path = os.path.join(tmp_dir, "metadata.json")

    faiss.write_index(idx, idx_path)
    metadata = [{"sequence_id": f"REF{i:03d}", "annotation": f"Gene {i}"} for i in range(N_REF)]
    with open(meta_path, "w") as f:
        json.dump(metadata, f)

    return idx_path, meta_path, vecs


@pytest.fixture(scope="module")
def index_files(tmp_path_factory):
    tmp = str(tmp_path_factory.mktemp("faiss"))
    return _make_index_files(tmp)


class TestFAISSService:

    def test_not_loaded_returns_empty(self):
        import app.services.faiss_service as fs
        fs._index_loaded = False
        fs._index = None
        result = fs.search([0.0] * FAKE_DIM, top_k=5)
        assert result == []

    def test_load_index(self, index_files):
        import app.services.faiss_service as fs
        import app.core.config as cfg
        idx_path, meta_path, _ = index_files
        cfg.settings.FAISS_INDEX_PATH    = idx_path
        cfg.settings.FAISS_METADATA_PATH = meta_path
        fs._index_loaded = False

        fs.load_index()
        assert fs.is_loaded() is True

    def test_search_returns_results(self, index_files):
        import app.services.faiss_service as fs
        query = list(np.random.default_rng(7).random(FAKE_DIM).astype(float))
        results = fs.search(query, top_k=5)
        assert len(results) == 5

    def test_search_respects_top_k(self, index_files):
        import app.services.faiss_service as fs
        for k in (1, 3, 5, 10):
            r = fs.search(list(np.random.default_rng(k).random(FAKE_DIM).astype(float)), top_k=k)
            assert len(r) == min(k, N_REF)

    def test_result_schema(self, index_files):
        import app.services.faiss_service as fs
        results = fs.search(list(np.random.default_rng(0).random(FAKE_DIM).astype(float)), top_k=3)
        for r in results:
            assert "rank" in r
            assert "sequence_id" in r
            assert "similarity_score" in r
            assert isinstance(r["similarity_score"], float)

    def test_ranks_are_ordered(self, index_files):
        import app.services.faiss_service as fs
        results = fs.search(list(np.random.default_rng(1).random(FAKE_DIM).astype(float)), top_k=5)
        scores = [r["similarity_score"] for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_identical_query_gives_high_score(self, index_files):
        """Query with a reference vector should return score ≈ 1.0 for itself."""
        import app.services.faiss_service as fs
        _, _, vecs = index_files
        query = list(vecs[0].astype(float))   # exact reference vector
        results = fs.search(query, top_k=1)
        assert results[0]["similarity_score"] > 0.99

    def test_build_index(self, tmp_path):
        """build_index() creates readable index + metadata files."""
        import app.services.faiss_service as fs
        import app.core.config as cfg

        idx_path  = str(tmp_path / "idx.faiss")
        meta_path = str(tmp_path / "meta.json")
        cfg.settings.FAISS_INDEX_PATH    = idx_path
        cfg.settings.FAISS_METADATA_PATH = meta_path

        rng  = np.random.default_rng(99)
        vecs = [list(rng.random(FAKE_DIM).astype(float)) for _ in range(10)]
        meta = [{"sequence_id": f"S{i}", "annotation": f"A{i}"} for i in range(10)]

        fs.build_index(vecs, meta)

        assert os.path.exists(idx_path)
        assert os.path.exists(meta_path)

        # Reload and search
        fs._index_loaded = False
        fs.load_index()
        assert fs.is_loaded()

        q = list(rng.random(FAKE_DIM).astype(float))
        r = fs.search(q, top_k=3)
        assert len(r) == 3
