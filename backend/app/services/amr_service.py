"""
GenomeLens AI — AMR classification service.

Architecture: DNABERT-2 (frozen) → CLS embedding → Logistic Regression
Trained on: CARD (Comprehensive Antibiotic Resistance Database)
Model artifact: {MODEL_DIR}/amr/model.pkl

IMPORTANT: This is preliminary model-based AMR classification.
           It is NOT clinical diagnosis or a definitive AMR result.
"""
import os
import joblib
import numpy as np
from typing import Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_classifier = None
_label_classes: list = []
_model_loaded: bool = False
_model_version: str = "unknown"

MODEL_PATH = os.path.join(settings.MODEL_DIR, "amr", "model.pkl")


def load_model() -> None:
    """Load trained AMR classifier from MODEL_PATH. Safe if file absent."""
    global _classifier, _label_classes, _model_loaded, _model_version

    if not os.path.exists(MODEL_PATH):
        logger.info("AMR model not found at %s — not loaded.", MODEL_PATH)
        return

    try:
        artifact = joblib.load(MODEL_PATH)
        _classifier    = artifact["model"]
        _label_classes = artifact["label_classes"]
        _model_version = artifact.get("version", "1.0")
        _model_loaded  = True
        logger.info(
            "AMR classifier loaded — %d classes, version %s",
            len(_label_classes), _model_version,
        )
    except Exception as exc:
        logger.warning("AMR model load failed: %s", exc)


def is_loaded() -> bool:
    return _model_loaded


def predict(embedding: Optional[list]) -> dict:
    """
    Predict AMR category from a 768-dim DNABERT-2 embedding.
    Returns dict matching AMRResult schema.
    NOT a clinical diagnostic result.
    """
    if not _model_loaded or embedding is None:
        return {
            "prediction": "NOT CONNECTED",
            "confidence": None,
            "status": "unknown",
            "note": "AMR classifier not yet integrated." if not _model_loaded
                    else "Embedding unavailable (DNABERT-2 not loaded).",
        }

    try:
        vec = np.array(embedding, dtype=np.float32).reshape(1, -1)
        proba = _classifier.predict_proba(vec)[0]
        top_idx = int(np.argmax(proba))
        label = _label_classes[top_idx]
        confidence = round(float(proba[top_idx]), 4)

        # Derive a simple status label
        label_lower = label.lower()
        if "non" in label_lower or "susceptible" in label_lower or label_lower == "none":
            status = "not_detected"
        else:
            status = "detected"

        return {
            "prediction": label,
            "confidence": confidence,
            "status": status,
            "note": (
                f"Model v{_model_version}. Preliminary research prediction only. "
                "Not a clinical AMR diagnosis."
            ),
        }
    except Exception as exc:
        logger.error("AMR inference error: %s", exc)
        return {
            "prediction": "INFERENCE ERROR",
            "confidence": None,
            "status": "unknown",
            "note": str(exc),
        }
