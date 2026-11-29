"""
GenomeLens AI — DNABERT-2 embedding service.
Model loaded ONCE at startup and reused for all requests.

Compatibility note:
  transformers >= 4.36 raises a config_class mismatch when using AutoModel
  with trust_remote_code=True for DNABERT-2-117M.
  Fix: load the custom BertConfig from the remote module, then instantiate
  BertModel directly — bypassing AutoModel's strict config-class check.
"""
from __future__ import annotations
import time
from typing import Optional
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Module-level singletons — loaded once
_tokenizer = None
_model = None
_device: Optional[str] = None
_model_loaded: bool = False
_load_error: Optional[str] = None

EMBEDDING_DIM = 768  # DNABERT-2-117M hidden size


def load_model() -> None:
    """
    Load DNABERT-2 tokenizer and model once at startup.
    Gracefully sets _load_error if unavailable — never crashes the API.
    """
    global _tokenizer, _model, _device, _model_loaded, _load_error

    try:
        import torch
        from transformers import AutoTokenizer, AutoConfig, BertModel

        # Resolve device
        raw = settings.DEVICE
        _device = "cuda" if (raw == "auto" and torch.cuda.is_available()) else (
            "cuda" if raw == "cuda" else "cpu"
        )

        logger.info("Loading DNABERT-2 '%s' on %s", settings.DNABERT_MODEL_NAME, _device)
        t0 = time.time()

        # Tokenizer — standard AutoTokenizer works fine
        _tokenizer = AutoTokenizer.from_pretrained(
            settings.DNABERT_MODEL_NAME,
            trust_remote_code=True,
        )

        # Config — use AutoConfig with trust_remote_code to get the custom BertConfig
        config = AutoConfig.from_pretrained(
            settings.DNABERT_MODEL_NAME,
            trust_remote_code=True,
        )

        # Model — BertModel accepts any BertConfig subclass without the
        # config_class mismatch that AutoModel raises in transformers >= 4.36.
        # ignore_mismatched_sizes suppresses the benign pooler "newly initialized"
        # warning; we use last_hidden_state CLS directly, not the pooler.
        _model = BertModel.from_pretrained(
            settings.DNABERT_MODEL_NAME,
            config=config,
            trust_remote_code=True,
            ignore_mismatched_sizes=True,
        )
        _model.eval()
        _model.to(_device)

        elapsed = round(time.time() - t0, 2)
        logger.info("DNABERT-2 ready in %.2fs on %s", elapsed, _device)
        _model_loaded = True

    except Exception as exc:
        _load_error = str(exc)
        logger.warning(
            "DNABERT-2 load failed: %s — embedding endpoints degraded.", _load_error
        )


def is_loaded() -> bool:
    return _model_loaded


def get_status() -> str:
    if _model_loaded:
        return f"DNABERT-2 loaded on {_device}"
    if _load_error:
        return f"DNABERT-2 unavailable: {_load_error}"
    return "DNABERT-2 not yet initialised."


def generate_embedding(sequence: str) -> Optional[list]:
    """
    Generate a 768-dim CLS-token embedding for a DNA sequence.
    Returns list[float] or None if model is unavailable.
    Sequence must contain only A/T/G/C (already validated upstream).
    """
    if not _model_loaded:
        return None

    import torch

    t0 = time.time()
    with torch.no_grad():
        inputs = _tokenizer(
            sequence,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            padding=True,
        )
        inputs = {k: v.to(_device) for k, v in inputs.items()}
        outputs = _model(**inputs)
        # CLS token = position 0 of last_hidden_state
        cls_vec = outputs.last_hidden_state[:, 0, :].squeeze(0)
        result = cls_vec.cpu().tolist()

    logger.debug("Embedding generated in %.3fs dim=%d", time.time() - t0, len(result))
    return result
