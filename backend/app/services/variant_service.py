"""
GenomeLens AI — Variant comparison service.

Phase 7: Extended with optional prediction comparison via DNABERT-2 + classifiers.
DISCLAIMER: positional difference + prediction comparison ONLY.
            This is NOT pathogenicity assessment or clinical interpretation.
"""
from typing import List, Optional
import numpy as np
from app.core.logging import get_logger

logger = get_logger(__name__)

MAX_DIFFS_RETURNED = 200


def compare(ref: str, var: str, include_predictions: bool = False) -> dict:
    """
    1. Find positional nucleotide differences between ref and var.
    2. Optionally run both through DNABERT-2 + classifiers and compare predictions.
    """
    ref = ref.strip().upper()
    var = var.strip().upper()

    diffs: List[dict] = []
    min_len = min(len(ref), len(var))
    for i in range(min_len):
        if ref[i] != var[i]:
            diffs.append({"position": i + 1, "reference": ref[i], "variant": var[i]})

    logger.info("Variant diff: ref=%d bp  var=%d bp  diffs=%d", len(ref), len(var), len(diffs))

    pred_cmp = None
    pred_ref_label = "NOT CONNECTED"
    pred_var_label = "NOT CONNECTED"
    pred_changed: Optional[bool] = None

    if include_predictions:
        pred_cmp = _compare_predictions(ref, var)
        pred_ref_label = pred_cmp.get("gene_family_ref") or "NOT CONNECTED"
        pred_var_label = pred_cmp.get("gene_family_var") or "NOT CONNECTED"
        pred_changed   = pred_cmp.get("gene_family_changed")

    return {
        "status": "complete",
        "total_differences": len(diffs),
        "length_ref": len(ref),
        "length_var": len(var),
        "differences": diffs[:MAX_DIFFS_RETURNED],
        "prediction_ref": pred_ref_label,
        "prediction_var": pred_var_label,
        "prediction_changed": pred_changed,
        "prediction_comparison": pred_cmp,
        "note": (
            "Positional difference analysis. "
            "Prediction comparison included — see prediction_comparison field. "
            "NOT pathogenicity assessment."
            if include_predictions
            else "Positional difference analysis only."
        ),
    }


# ─────────────────────────────────────────────────────────────
# Internal helpers
# ─────────────────────────────────────────────────────────────

def _compare_predictions(ref: str, var: str) -> dict:
    """Run both sequences through DNABERT-2 + classifiers and compare."""
    from app.services import dnabert_service, gene_family_service, amr_service

    base_note = "Sequence-level prediction comparison only. Not pathogenicity assessment."

    if not dnabert_service.is_loaded():
        return {
            "gene_family_ref": None,
            "gene_family_var": None,
            "gene_family_changed": None,
            "amr_ref": None,
            "amr_var": None,
            "amr_changed": None,
            "embedding_cosine_similarity": None,
            "note": f"DNABERT-2 not loaded. {base_note}",
        }

    emb_ref = dnabert_service.generate_embedding(ref)
    emb_var = dnabert_service.generate_embedding(var)

    cosine_sim = None
    if emb_ref and emb_var:
        cosine_sim = _cosine(emb_ref, emb_var)

    gf_ref = gene_family_service.predict(emb_ref)
    gf_var = gene_family_service.predict(emb_var)
    amr_ref = amr_service.predict(emb_ref)
    amr_var = amr_service.predict(emb_var)

    gf_ref_label  = gf_ref.get("prediction")
    gf_var_label  = gf_var.get("prediction")
    amr_ref_label = amr_ref.get("prediction")
    amr_var_label = amr_var.get("prediction")

    gf_changed: Optional[bool] = None
    if gf_ref_label not in (None, "NOT CONNECTED") and gf_var_label not in (None, "NOT CONNECTED"):
        gf_changed = gf_ref_label != gf_var_label

    amr_changed: Optional[bool] = None
    if amr_ref_label not in (None, "NOT CONNECTED") and amr_var_label not in (None, "NOT CONNECTED"):
        amr_changed = amr_ref_label != amr_var_label

    return {
        "gene_family_ref": gf_ref_label,
        "gene_family_var": gf_var_label,
        "gene_family_changed": gf_changed,
        "amr_ref": amr_ref_label,
        "amr_var": amr_var_label,
        "amr_changed": amr_changed,
        "embedding_cosine_similarity": cosine_sim,
        "note": base_note,
    }


def _cosine(a: list, b: list) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    denom = (np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0:
        return 0.0
    return round(float(np.dot(va, vb) / denom), 6)
