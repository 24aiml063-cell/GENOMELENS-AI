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


def compare_variants(ref_sequence: str, var_sequence: str,
                     include_predictions: bool = False) -> dict:
    """
    Positional variant comparison.
    demo : always local diff only (no DNABERT-2 prediction compare)
    live : calls POST /api/v1/variants/compare with include_predictions flag
    """
    if APP_MODE == "live":
        return _live_compare_variants(ref_sequence, var_sequence, include_predictions)
    return _local_compare_variants(ref_sequence, var_sequence)


def get_explainability_result(sequence_id: str, sequence: str) -> dict:
    """
    Attention-based token importance from DNABERT-2.
    demo : returns unavailable stub
    live : POST /api/v1/explainability
    """
    if APP_MODE == "live":
        return _live_explainability(sequence_id, sequence)
    return _mock_explainability()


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
            "analysis_id":      data.get("analysis_id"),          # for Reports page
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


def _live_compare_variants(ref_sequence: str, var_sequence: str,
                           include_predictions: bool = False) -> dict:
    """Call POST /api/v1/variants/compare on the FastAPI backend."""
    try:
        import requests
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/variants/compare",
            json={
                "reference_sequence": ref_sequence,
                "mutated_sequence": var_sequence,
                "include_predictions": include_predictions,
            },
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "status":             data.get("status", "complete"),
            "total_differences":  data.get("total_differences", 0),
            "length_ref":         data.get("length_ref", len(ref_sequence)),
            "length_var":         data.get("length_var", len(var_sequence)),
            "differences":        data.get("differences", []),
            "prediction_ref":     data.get("prediction_ref", NOT_CONNECTED),
            "prediction_var":     data.get("prediction_var", NOT_CONNECTED),
            "prediction_changed": data.get("prediction_changed"),
            "prediction_comparison": data.get("prediction_comparison"),
            "note":               data.get("note", ""),
        }
    except Exception as exc:
        # Fall back to local diff on backend error
        result = _local_compare_variants(ref_sequence, var_sequence)
        result["note"] = f"Backend error — local diff only. ({exc})"
        return result


def _local_compare_variants(ref_sequence: str, var_sequence: str) -> dict:
    """Pure-Python positional diff — always available, no backend needed."""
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
        "prediction_comparison": None,
        "note": "Positional difference analysis only.",
    }


def _live_explainability(sequence_id: str, sequence: str) -> dict:
    """Call POST /api/v1/explainability on the FastAPI backend."""
    try:
        import requests
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/explainability",
            json={"sequence_id": sequence_id, "sequence": sequence},
            timeout=120,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as exc:
        return _mock_explainability(str(exc))


def _mock_explainability(error_msg: str = "") -> dict:
    return {
        "method": "not_available",
        "status": "model_not_loaded",
        "sequence_id": "",
        "sequence_length": 0,
        "tokens": [],
        "importance_scores": [],
        "token_details": [],
        "note": f"Explainability requires live mode + DNABERT-2. {error_msg}".strip(),
    }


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
