"""
Phase 4/6 tests — Gene Family and AMR classifier services.
Uses a synthetic model artifact so no real training data is needed.
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
import numpy as np
import joblib

FAKE_DIM = 768
FAKE_GF_CLASSES  = ["Kinase", "Transporter", "Receptor"]
FAKE_AMR_CLASSES = ["Beta-lactamase", "Non-resistant", "Efflux pump"]


def _make_artifact(classes, path):
    """Create a minimal sklearn Pipeline artifact for testing."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline

    n = len(classes)
    X = np.random.default_rng(42).random((n * 10, FAKE_DIM)).astype(np.float32)
    y = np.array(list(range(n)) * 10)

    clf = Pipeline([("sc", StandardScaler()), ("lr", LogisticRegression(max_iter=200))])
    clf.fit(X, y)

    os.makedirs(os.path.dirname(path), exist_ok=True)
    joblib.dump({"model": clf, "label_classes": classes, "version": "test-1.0"}, path)


# ------------------------------------------------------------------ fixtures

@pytest.fixture(scope="module")
def gf_model(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("models")
    path = str(tmp / "gene_family" / "model.pkl")
    _make_artifact(FAKE_GF_CLASSES, path)
    return path


@pytest.fixture(scope="module")
def amr_model(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("models")
    path = str(tmp / "amr" / "model.pkl")
    _make_artifact(FAKE_AMR_CLASSES, path)
    return path


# ------------------------------------------------------------------ gene family

class TestGeneFamilyService:

    def test_not_loaded_returns_not_connected(self):
        import importlib
        import app.services.gene_family_service as gf
        # Fresh state (model not loaded)
        result = gf.predict(None)
        assert result["prediction"] == "NOT CONNECTED"
        assert result["confidence"] is None

    def test_load_and_predict(self, gf_model):
        import app.services.gene_family_service as gf
        # Monkey-patch MODEL_PATH for this test
        original = gf.MODEL_PATH
        gf.MODEL_PATH = gf_model
        gf._model_loaded = False
        gf._classifier = None

        gf.load_model()
        assert gf.is_loaded() is True

        emb = list(np.random.default_rng(0).random(FAKE_DIM).astype(float))
        result = gf.predict(emb)

        assert result["prediction"] in FAKE_GF_CLASSES
        assert result["confidence"] is not None
        assert 0.0 <= result["confidence"] <= 1.0
        assert len(result["top_classes"]) <= 3

        # Restore
        gf.MODEL_PATH = original

    def test_confidence_in_range(self, gf_model):
        import app.services.gene_family_service as gf
        gf.MODEL_PATH = gf_model
        gf._model_loaded = False
        gf.load_model()

        for _ in range(5):
            emb = list(np.random.default_rng().random(FAKE_DIM).astype(float))
            r = gf.predict(emb)
            if r["confidence"] is not None:
                assert 0.0 <= r["confidence"] <= 1.0


# ------------------------------------------------------------------ AMR

class TestAMRService:

    def test_not_loaded_returns_not_connected(self):
        import app.services.amr_service as amr
        result = amr.predict(None)
        assert result["prediction"] == "NOT CONNECTED"
        assert result["status"] == "unknown"

    def test_load_and_predict(self, amr_model):
        import app.services.amr_service as amr
        original = amr.MODEL_PATH
        amr.MODEL_PATH = amr_model
        amr._model_loaded = False
        amr._classifier = None

        amr.load_model()
        assert amr.is_loaded() is True

        emb = list(np.random.default_rng(1).random(FAKE_DIM).astype(float))
        result = amr.predict(emb)

        assert result["prediction"] in FAKE_AMR_CLASSES
        assert result["confidence"] is not None
        assert result["status"] in ("detected", "not_detected")
        assert "Not a clinical" in result["note"]

        amr.MODEL_PATH = original

    def test_confidence_in_range(self, amr_model):
        import app.services.amr_service as amr
        amr.MODEL_PATH = amr_model
        amr._model_loaded = False
        amr.load_model()

        for _ in range(5):
            emb = list(np.random.default_rng().random(FAKE_DIM).astype(float))
            r = amr.predict(emb)
            if r["confidence"] is not None:
                assert 0.0 <= r["confidence"] <= 1.0
