"""
GenomeLens AI — Integration tests (Phase 6).
Tests the full analysis pipeline end-to-end using demo model artifacts.
No real datasets or DNABERT-2 required (graceful degradation verified).
"""
import sys, os, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import numpy as np
import joblib
import faiss
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

FAKE_DIM = 768
FAKE_GF_CLASSES  = ["Protein kinase", "Transmembrane transporter", "DNA-binding protein"]
FAKE_AMR_CLASSES = ["Beta-lactamase", "Non-resistant", "Efflux pump"]


def _build_model_artifact(classes, path):
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline
    rng = np.random.default_rng(99)
    n = len(classes)
    X = rng.random((n * 20, FAKE_DIM)).astype(np.float32)
    y = np.array(list(range(n)) * 20)
    clf = Pipeline([("sc", StandardScaler()), ("lr", LogisticRegression(max_iter=200))])
    clf.fit(X, y)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    joblib.dump({"model": clf, "label_classes": classes, "version": "test-1.0"}, path)
    return path


def _build_faiss_index(tmp_dir):
    rng = np.random.default_rng(42)
    vecs = rng.random((30, FAKE_DIM)).astype(np.float32)
    faiss.normalize_L2(vecs)
    idx = faiss.IndexFlatIP(FAKE_DIM)
    idx.add(vecs)
    idx_path  = os.path.join(tmp_dir, "index.faiss")
    meta_path = os.path.join(tmp_dir, "metadata.json")
    faiss.write_index(idx, idx_path)
    metadata = [{"sequence_id": f"REF{i:03d}", "annotation": f"Gene {i}"} for i in range(30)]
    with open(meta_path, "w") as f:
        json.dump(metadata, f)
    return idx_path, meta_path


# ── Helpers ──────────────────────────────────────────────────────────────────

SAMPLE_SEQUENCE    = "ATGCATGCATGCATGCATGCATGCATGC"
SAMPLE_SEQUENCE_ID = "integration_seq_001"
LONG_SEQUENCE      = "ATGC" * 100
INVALID_SEQUENCE   = "ATGCXYZ"
EMPTY_SEQUENCE     = ""


# ── Test 1: Health ────────────────────────────────────────────────────────────

class TestHealthEndpoint:
    def test_health_200(self):
        r = client.get("/health")
        assert r.status_code == 200

    def test_health_schema(self):
        data = client.get("/health").json()
        for key in ("status", "app", "version", "dnabert", "gene_family_model", "amr_model"):
            assert key in data


# ── Test 2: FASTA Validation ──────────────────────────────────────────────────

class TestFASTAValidation:
    def test_valid_sequence_passes(self):
        r = client.post("/api/v1/analyze", json={
            "sequence_id": "v1", "sequence": SAMPLE_SEQUENCE
        })
        assert r.status_code == 200

    def test_invalid_chars_rejected(self):
        r = client.post("/api/v1/analyze", json={
            "sequence_id": "v2", "sequence": INVALID_SEQUENCE
        })
        assert r.status_code == 422

    def test_empty_sequence_rejected(self):
        r = client.post("/api/v1/analyze", json={
            "sequence_id": "v3", "sequence": EMPTY_SEQUENCE
        })
        assert r.status_code == 422

    def test_long_sequence_accepted(self):
        r = client.post("/api/v1/analyze", json={
            "sequence_id": "long_01", "sequence": LONG_SEQUENCE
        })
        assert r.status_code == 200


# ── Test 3: Analysis Pipeline ─────────────────────────────────────────────────

class TestAnalysisPipeline:
    def test_response_schema(self):
        r = client.post("/api/v1/analyze", json={
            "sequence_id": SAMPLE_SEQUENCE_ID, "sequence": SAMPLE_SEQUENCE
        })
        assert r.status_code == 200
        data = r.json()
        for key in ("status", "sequence_id", "gene_family", "amr", "similarity", "embedding_status"):
            assert key in data

    def test_gene_family_field(self):
        data = client.post("/api/v1/analyze", json={
            "sequence_id": "gf_test", "sequence": SAMPLE_SEQUENCE
        }).json()
        gf = data["gene_family"]
        assert "prediction" in gf
        assert "confidence" in gf
        assert "note" in gf

    def test_amr_field(self):
        data = client.post("/api/v1/analyze", json={
            "sequence_id": "amr_test", "sequence": SAMPLE_SEQUENCE
        }).json()
        amr = data["amr"]
        assert "prediction" in amr
        assert "status" in amr

    def test_similarity_field(self):
        data = client.post("/api/v1/analyze", json={
            "sequence_id": "sim_test", "sequence": SAMPLE_SEQUENCE
        }).json()
        sim = data["similarity"]
        assert "results" in sim
        assert isinstance(sim["results"], list)

    def test_multiple_different_sequences(self):
        """Different sequences must return responses without error."""
        seqs = [
            ("ATGC" * 5, "seq_a"),
            ("GCTA" * 5, "seq_b"),
            ("TTTT" * 5, "seq_c"),
            ("AAAA" * 5, "seq_d"),
        ]
        for seq, sid in seqs:
            r = client.post("/api/v1/analyze", json={"sequence_id": sid, "sequence": seq})
            assert r.status_code == 200, f"Failed for {sid}"


# ── Test 4: Variant Comparison ────────────────────────────────────────────────

class TestVariantComparison:
    def test_no_diff_identical(self):
        r = client.post("/api/v1/variants/compare", json={
            "reference_sequence": "ATGCATGC",
            "mutated_sequence":   "ATGCATGC",
        })
        assert r.status_code == 200
        assert r.json()["total_differences"] == 0

    def test_single_diff(self):
        r = client.post("/api/v1/variants/compare", json={
            "reference_sequence": "ATGCATGC",
            "mutated_sequence":   "ATGCTTGC",
        })
        data = r.json()
        assert data["total_differences"] == 1
        assert data["differences"][0]["position"] == 5

    def test_multiple_diffs(self):
        r = client.post("/api/v1/variants/compare", json={
            "reference_sequence": "AAAAAAAA",
            "mutated_sequence":   "ATGATGAT",
        })
        data = r.json()
        assert data["total_differences"] > 0

    def test_different_length_sequences(self):
        r = client.post("/api/v1/variants/compare", json={
            "reference_sequence": "ATGCATGCAT",
            "mutated_sequence":   "ATGC",
        })
        assert r.status_code == 200
        data = r.json()
        assert data["length_ref"] == 10
        assert data["length_var"] == 4

    def test_invalid_reference_rejected(self):
        r = client.post("/api/v1/variants/compare", json={
            "reference_sequence": "ATGCXYZ",
            "mutated_sequence": "ATGCATGC",
        })
        assert r.status_code == 422

    def test_include_predictions_flag(self):
        r = client.post("/api/v1/variants/compare", json={
            "reference_sequence": "ATGCATGC",
            "mutated_sequence":   "TTGCATGC",
            "include_predictions": True,
        })
        assert r.status_code == 200
        data = r.json()
        # Predictions may be NOT CONNECTED if DNABERT-2 not loaded — that is acceptable
        assert "prediction_ref" in data
        assert "prediction_var" in data


# ── Test 5: Similarity Endpoint ───────────────────────────────────────────────

class TestSimilarityEndpoint:
    def test_returns_200(self):
        r = client.post("/api/v1/similarity", json={
            "sequence_id": "sim_01", "sequence": SAMPLE_SEQUENCE
        })
        assert r.status_code == 200

    def test_schema(self):
        data = client.post("/api/v1/similarity", json={
            "sequence_id": "sim_02", "sequence": SAMPLE_SEQUENCE
        }).json()
        assert "status" in data
        assert "results" in data
        assert "note" in data


# ── Test 6: Explainability Endpoint ──────────────────────────────────────────

class TestExplainabilityEndpoint:
    def test_returns_200(self):
        r = client.post("/api/v1/explainability", json={
            "sequence_id": "ex_01", "sequence": SAMPLE_SEQUENCE
        })
        assert r.status_code == 200

    def test_schema(self):
        data = client.post("/api/v1/explainability", json={
            "sequence_id": "ex_02", "sequence": SAMPLE_SEQUENCE
        }).json()
        for key in ("method", "status", "tokens", "importance_scores", "note"):
            assert key in data

    def test_invalid_sequence_rejected(self):
        r = client.post("/api/v1/explainability", json={
            "sequence_id": "ex_bad", "sequence": "ATGCXYZ"
        })
        assert r.status_code == 422

    def test_tokens_scores_same_length(self):
        data = client.post("/api/v1/explainability", json={
            "sequence_id": "ex_03", "sequence": "ATGCATGCATGCATGC"
        }).json()
        assert len(data["tokens"]) == len(data["importance_scores"])


# ── Test 7: Stats Endpoint ────────────────────────────────────────────────────

class TestStatsEndpoint:
    def test_returns_200(self):
        r = client.get("/api/v1/stats")
        assert r.status_code == 200

    def test_schema(self):
        data = client.get("/api/v1/stats").json()
        for key in ("status", "sequences_analyzed", "total_analyses",
                    "gene_families_found", "amr_detections"):
            assert key in data

    def test_all_counts_non_negative(self):
        data = client.get("/api/v1/stats").json()
        for key in ("sequences_analyzed", "total_analyses",
                    "gene_families_found", "amr_detections"):
            assert data[key] >= 0


# ── Test 8: Reports Endpoint ─────────────────────────────────────────────────

class TestReportsEndpoint:
    def test_unknown_id_returns_404_or_503(self):
        """
        Returns 404 when DB is available and analysis_id doesn't exist.
        Returns 503 when DB is unavailable (expected in CI without PostgreSQL).
        Both are valid responses for an unknown analysis ID.
        """
        r = client.get("/api/v1/reports/nonexistent-analysis-id")
        assert r.status_code in (404, 503)

    def test_404_message_informative(self):
        r = client.get("/api/v1/reports/does-not-exist")
        data = r.json()
        assert "detail" in data

# ── Test 9: Error Handling ────────────────────────────────────────────────────

class TestErrorHandling:
    def test_missing_sequence_id_field(self):
        r = client.post("/api/v1/analyze", json={"sequence": "ATGC"})
        assert r.status_code == 422

    def test_missing_sequence_field(self):
        r = client.post("/api/v1/analyze", json={"sequence_id": "x"})
        assert r.status_code == 422

    def test_variant_missing_reference(self):
        r = client.post("/api/v1/variants/compare", json={"mutated_sequence": "ATGC"})
        assert r.status_code == 422

    def test_explainability_missing_body(self):
        r = client.post("/api/v1/explainability", json={})
        assert r.status_code == 422
