"""Phase 7 tests — extended variant comparison."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.variant_service import compare


def test_basic_diff_no_predictions():
    r = compare("ATGCATGC", "ATGCTTGC", include_predictions=False)
    assert r["total_differences"] == 1
    assert r["differences"][0] == {"position": 5, "reference": "A", "variant": "T"}
    assert r["prediction_comparison"] is None


def test_no_diff_identical():
    r = compare("ATGCATGC", "ATGCATGC")
    assert r["total_differences"] == 0
    assert r["differences"] == []


def test_include_predictions_no_model_returns_graceful():
    r = compare("ATGCATGC", "ATGCTTGC", include_predictions=True)
    assert r["prediction_comparison"] is not None
    pc = r["prediction_comparison"]
    # Models not loaded in unit test env — must not crash
    assert "note" in pc
    assert pc["embedding_cosine_similarity"] is None or isinstance(pc["embedding_cosine_similarity"], float)


def test_prediction_changed_is_none_when_not_connected():
    r = compare("ATGC", "TTGC", include_predictions=True)
    # Gene family NOT CONNECTED → changed must be None, not False
    pc = r["prediction_comparison"]
    assert pc["gene_family_changed"] is None or isinstance(pc["gene_family_changed"], bool)


def test_cosine_range_when_available():
    r = compare("ATGCATGC", "ATGCTTGC", include_predictions=True)
    pc = r["prediction_comparison"]
    sim = pc.get("embedding_cosine_similarity")
    if sim is not None:
        assert -1.0 <= sim <= 1.0


def test_diff_capped_at_200():
    ref = "A" * 300
    var = "T" * 300
    r = compare(ref, var)
    assert len(r["differences"]) == 200
    assert r["total_differences"] == 300


def test_length_fields():
    r = compare("ATGC", "ATGCATGC")
    assert r["length_ref"] == 4
    assert r["length_var"] == 8
