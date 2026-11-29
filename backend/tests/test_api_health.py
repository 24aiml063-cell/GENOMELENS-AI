"""
Tests for FastAPI health endpoint and routing.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_returns_200():
    r = client.get("/health")
    assert r.status_code == 200


def test_health_has_status_ok():
    r = client.get("/health")
    data = r.json()
    assert data["status"] == "ok"
    assert data["app"] == "GenomeLens AI"


def test_docs_accessible():
    r = client.get("/docs")
    assert r.status_code == 200


def test_analyze_valid_sequence():
    payload = {"sequence_id": "test_001", "sequence": "ATGCATGCATGC"}
    r = client.post("/api/v1/analyze", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["sequence_id"] == "test_001"
    assert "gene_family" in data
    assert "amr" in data


def test_analyze_invalid_sequence():
    payload = {"sequence_id": "bad_001", "sequence": "ATGCXYZ"}
    r = client.post("/api/v1/analyze", json=payload)
    # Pydantic rejects invalid chars at schema level
    assert r.status_code == 422


def test_stats_returns_200():
    r = client.get("/api/v1/stats")
    assert r.status_code == 200
    data = r.json()
    assert "total_analyses" in data


def test_variant_compare():
    payload = {
        "reference_sequence": "ATGCATGC",
        "mutated_sequence":   "ATGCTTGC",
    }
    r = client.post("/api/v1/variants/compare", json=payload)
    assert r.status_code == 200
    data = r.json()
    assert data["total_differences"] == 1
    assert data["differences"][0]["position"] == 5
    assert data["differences"][0]["reference"] == "A"
    assert data["differences"][0]["variant"] == "T"


def test_variant_compare_invalid_ref():
    payload = {
        "reference_sequence": "ATGCXYZ",
        "mutated_sequence": "ATGCATGC",
    }
    r = client.post("/api/v1/variants/compare", json=payload)
    assert r.status_code == 422
