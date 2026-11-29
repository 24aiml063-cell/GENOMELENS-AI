"""Phase 7 tests — explainability service and endpoint."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.explainability_service import get_token_importance

client = TestClient(app)


# ── Service tests (no model loaded in unit test env) ─────────────────────────

def test_returns_dict():
    r = get_token_importance("ATGCATGC", "test_seq")
    assert isinstance(r, dict)


def test_has_required_keys():
    r = get_token_importance("ATGCATGC", "test_seq")
    for key in ("method", "status", "note", "tokens", "importance_scores"):
        assert key in r


def test_model_not_loaded_status():
    from app.services import dnabert_service
    if not dnabert_service.is_loaded():
        r = get_token_importance("ATGCATGC", "seq1")
        assert r["status"] == "model_not_loaded"
        assert r["method"] == "not_available"


def test_note_contains_disclaimer():
    r = get_token_importance("ATGCATGC", "seq1")
    assert len(r["note"]) > 0


def test_scores_non_negative_when_available():
    r = get_token_importance("ATGCATGC", "seq1")
    for s in r.get("importance_scores", []):
        assert s >= 0.0


def test_tokens_and_scores_same_length():
    r = get_token_importance("ATGCATGCATGC", "seq2")
    assert len(r["tokens"]) == len(r["importance_scores"])


# ── API endpoint tests ────────────────────────────────────────────────────────

def test_explainability_endpoint_200():
    r = client.post("/api/v1/explainability",
                    json={"sequence_id": "seq_001", "sequence": "ATGCATGC"})
    assert r.status_code == 200


def test_explainability_invalid_sequence():
    r = client.post("/api/v1/explainability",
                    json={"sequence_id": "bad", "sequence": "ATGCXYZ"})
    assert r.status_code == 422


def test_explainability_response_schema():
    r = client.post("/api/v1/explainability",
                    json={"sequence_id": "seq_001", "sequence": "ATGCATGC"})
    data = r.json()
    assert "method" in data
    assert "status" in data
    assert "note"   in data
