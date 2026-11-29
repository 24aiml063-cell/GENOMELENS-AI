"""
GenomeLens AI — Gene Family classification service.

Architecture: DNABERT-2 (frozen) → CLS embedding → Logistic Regression
Trained on: UniProtKB / Swiss-Prot DNA sequences + gene family labels
Model artifact: {MODEL_DIR}/gene_family/model.pkl

Two operating modes:
  1. Model file present  → real inference
  2. Model file absent   → returns NOT CONNECTED (graceful degradation)
"""
import os
import joblib
import numpy as np
from typing import Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_classifier = None        # sklearn Pipeline (scaler + LogisticRegression)
_label_classes: list = [] # ordered label list
_model_loaded: bool = False
_model_version: str = "unknown"

MODEL_PATH = os.path.join(settings.MODEL_DIR, "gene_family", "model.pkl")
META_PATH  = os.path.join(settings.MODEL_DIR, "gene_family", "meta.json")


def load_model() -> None:
    """Load trained classifier from MODEL_PATH. Safe to call even if file absent."""
    global _classifier, _label_classes, _model_loaded, _model_version

    if not os.path.exists(MODEL_PATH):
        logger.info("Gene Family model not found at %s — not loaded.", MODEL_PATH)
        return

    try:
        artifact = joblib.load(MODEL_PATH)
        _classifier    = artifact["model"]
        _label_classes = artifact["label_classes"]
        _model_version = artifact.get("version", "1.0")
        _model_loaded  = True
        logger.info(
            "Gene Family classifier loaded — %d classes, version %s",
            len(_label_classes), _model_version,
        )
    except Exception as exc:
        logger.warning("Gene Family model load failed: %s", exc)


def is_loaded() -> bool:
    return _model_loaded


def predict(embedding: Optional[list]) -> dict:
    """
    Predict gene family from a 768-dim DNABERT-2 embedding.
    Returns a dict matching the GeneFamilyResult schema.
    """
    if not _model_loaded or embedding is None:
        return {
            "prediction": "NOT CONNECTED",
            "confidence": None,
            "top_classes": [],
            "note": "Gene Family classifier not yet integrated." if not _model_loaded
                    else "Embedding unavailable (DNABERT-2 not loaded).",
        }

    try:
        vec = np.array(embedding, dtype=np.float32).reshape(1, -1)
        proba = _classifier.predict_proba(vec)[0]          # shape (n_classes,)
        top_idx = int(np.argmax(proba))
        label = _label_classes[top_idx]
        confidence = round(float(proba[top_idx]), 4)

        # Top-3 classes
        top3_idx = np.argsort(proba)[::-1][:3]
        top_classes = [
            {"label": _label_classes[i], "confidence": round(float(proba[i]), 4)}
            for i in top3_idx
        ]

        return {
            "prediction": label,
            "confidence": confidence,
            "top_classes": top_classes,
            "note": f"Model v{_model_version}. Preliminary research prediction.",
        }
    except Exception as exc:
        logger.error("Gene Family inference error: %s", exc)
        return {
            "prediction": "INFERENCE ERROR",
            "confidence": None,
            "top_classes": [],
            "note": str(exc),
        }
