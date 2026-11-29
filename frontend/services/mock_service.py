"""
GenomeLens AI — Service layer
------------------------------
Controls how the frontend calls data services.

APP_MODE (set in frontend/.env):
  demo  — uses local mock data (default, no backend needed)
  live  — calls real FastAPI backend at BACKEND_URL

To switch to live mode:
  1. Start backend:  uvicorn app.main:app --reload  (from backend/)
  2. Set in frontend/.env:
       APP_MODE=live
       BACKEND_URL=http://localhost:8000
  3. Restart Streamlit
"""
import os
import time
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

APP_MODE   = os.getenv("APP_MODE",   "demo")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

# Kept for legacy references in UI files
NOT_CONNECTED  = "NOT CONNECTED"
AWAITING_MODEL = "Awaiting model inference"

# ─────────────────────────────────────────────────────────────────────────────
# Public API — signatures are IDENTICAL in demo and live mode
# ─────────────────────────────────────────────────────────────────────────────

def run_analysis(record) -> dict:
    """
    Run full DNA analysis pipeline.
    demo : returns mock NOT CONNECTED structure
    live : POST /api/v1/analyze
    """
    if APP_MODE == "live":
        return _live_analyze(record)
    return _mock_analyze(record)


def get_similarity_results(sequence: str) -> dict:
    """
    FAISS similarity search.
    demo : returns empty results
    live : POST /api/v1/similarity
    """
    if APP_MODE == "live":
        return _live_similarity(sequence)
    return _mock_similarity()


def get_dashboard_stats() -> dict:
    """
    Dashboard statistics.
    demo : returns -- placeholders
    live : GET /api/v1/stats
    """
    if APP_MODE == "live":
        return _live_stats()
    return _mock_stats()


def compare_variants(ref_sequence: str, var_sequence: str) -> dict:
    """
    Positional variant comparison.
    Always computed locally — no backend call needed.
    """
    diffs = []
    min_len = min(len(ref_sequence), len(var_sequence))
    for i in range(min_len):
        if ref_sequence[i] != var_sequence[i]:
            diffs.append({
                "position":  i + 1,
                "reference": ref_sequence[i],
                "variant":   var_sequence[i],
            })
    return {
        "status":            "complete",
        "total_differences": len(diffs),
        "length_ref":        len(ref_sequence),
        "length_var":        len(var_sequence),
        "differences":       diffs[:200],
        "prediction_ref":    NOT_CONNECTED,
        "prediction_var":    NOT_CONNECTED,
        "prediction_changed": None,
        "note": "Positional difference analysis only.",
    }


# ─────────────────────────────────────────────────────────────────────────────
# Live (FastAPI) implementations
# ─────────────────────────────────────────────────────────────────────────────

def _live_analyze(record) -> dict:
    try:
        import requests
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/analyze",
            json={"sequence_id": record.sequence_id, "sequence": record.sequence},
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        # Remap to frontend-expected dict shape
        return {
            "status":           data.get("status", "success"),
            "sequence_id":      data.get("sequence_id", record.sequence_id),
            "gene_family":      data.get("gene_family",  {"prediction": NOT_CONNECTED, "confidence": None, "top_classes": [], "note": ""}),
            "amr":              data.get("amr",           {"prediction": NOT_CONNECTED, "confidence": None, "status": "unknown", "note": ""}),
            "similarity":       data.get("similarity",    {"results": [], "note": ""}),
            "embedding_status": data.get("embedding_status", ""),
        }
    except Exception as exc:
        return _backend_error(str(exc))


def _live_similarity(sequence: str) -> dict:
    try:
        import requests
        # sequence_id not required for similarity — use a placeholder
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/similarity",
            json={"sequence_id": "query", "sequence": sequence},
            timeout=60,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "status":  data.get("status", "success"),
            "results": data.get("results", []),
            "note":    data.get("note", ""),
        }
    except Exception as exc:
        return {"status": "error", "results": [], "note": str(exc)}


def _live_stats() -> dict:
    try:
        import requests
        resp = requests.get(f"{BACKEND_URL}/api/v1/stats", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        return {
            "status":             data.get("status", "success"),
            "sequences_analyzed": str(data.get("sequences_analyzed", 0)),
            "total_analyses":     str(data.get("total_analyses", 0)),
            "gene_families_found": str(data.get("gene_families_found", 0)),
            "amr_detections":     str(data.get("amr_detections", 0)),
        }
    except Exception as exc:
        return {"status": "error", "sequences_analyzed": "--",
                "total_analyses": "--", "gene_families_found": "--",
                "amr_detections": "--"}


# ─────────────────────────────────────────────────────────────────────────────
# Mock implementations (demo mode)
# ─────────────────────────────────────────────────────────────────────────────

def _mock_analyze(record) -> dict:
    time.sleep(0.3)
    return {
        "status":      "demo",
        "sequence_id": record.sequence_id,
        "gene_family": {"prediction": NOT_CONNECTED, "confidence": None, "top_classes": [], "note": "Gene Family classifier not yet integrated."},
        "amr":         {"prediction": NOT_CONNECTED, "confidence": None, "status": "unknown", "note": "AMR classifier not yet integrated."},
        "similarity":  {"results": [], "note": "FAISS index not yet built."},
        "embedding_status": "DNABERT-2 not yet integrated.",
    }


def _mock_similarity() -> dict:
    return {
        "status":  "demo",
        "results": [],
        "note":    "FAISS index not yet available.",
    }


def _mock_stats() -> dict:
    return {
        "status":              "demo",
        "sequences_analyzed":  "--",
        "total_analyses":      "--",
        "gene_families_found": "--",
        "amr_detections":      "--",
    }


def _backend_error(msg: str) -> dict:
    """Friendly error dict returned when FastAPI is unreachable."""
    brief = msg[:120] if len(msg) > 120 else msg
    return {
        "status":      "error",
        "sequence_id": "",
        "gene_family": {"prediction": NOT_CONNECTED, "confidence": None, "top_classes": [], "note": brief},
        "amr":         {"prediction": NOT_CONNECTED, "confidence": None, "status": "unknown", "note": brief},
        "similarity":  {"results": [], "note": brief},
        "embedding_status": f"Backend error: {brief}",
    }
