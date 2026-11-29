"""
GenomeLens AI — Explainability service.

Method: Mean attention from the last transformer encoder layer across all heads,
        using the CLS token row (position 0).

This shows which input token positions the model attended to most when producing
the CLS representation used for classification.

DISCLAIMER:
  Attention weights indicate model focus — they do NOT establish biological
  causality, functional significance, or pathogenicity.
"""
from __future__ import annotations
from typing import Optional
from app.core.logging import get_logger

logger = get_logger(__name__)

_DISCLAIMER = (
    "Attention weights from the final encoder layer averaged across heads. "
    "These indicate which sequence regions the model attended to when generating "
    "the DNA embedding. They do NOT establish biological causality or functional significance."
)


def get_token_importance(sequence: str, sequence_id: str = "") -> dict:
    """
    Generate attention-based token importance scores for a DNA sequence.

    Returns a dict matching ExplainResponse schema.
    Falls back gracefully if DNABERT-2 is not loaded.
    """
    from app.services.dnabert_service import (
        _tokenizer, _model, _model_loaded, _device, EMBEDDING_DIM
    )

    if not _model_loaded or _tokenizer is None or _model is None:
        return {
            "method": "not_available",
            "status": "model_not_loaded",
            "sequence_id": sequence_id,
            "sequence_length": len(sequence),
            "tokens": [],
            "importance_scores": [],
            "token_details": [],
            "note": "Explainability requires DNABERT-2 to be loaded.",
        }

    try:
        import torch

        with torch.no_grad():
            inputs = _tokenizer(
                sequence,
                return_tensors="pt",
                truncation=True,
                max_length=512,
                padding=True,
            )
            inputs = {k: v.to(_device) for k, v in inputs.items()}

            # output_attentions=True returns tuple of attention tensors
            outputs = _model(**inputs, output_attentions=True)

        # attentions: tuple of (batch, heads, seq_len, seq_len), one per layer
        # Use the last layer
        last_attn = outputs.attentions[-1]          # (1, heads, seq_len, seq_len)
        # Average across heads
        mean_attn = last_attn[0].mean(dim=0)        # (seq_len, seq_len)
        # CLS token row — how much attention CLS pays to each position
        cls_row = mean_attn[0]                      # (seq_len,)
        cls_row = cls_row.cpu().tolist()

        # Decode tokens (skip special tokens [CLS], [SEP], [PAD])
        input_ids = inputs["input_ids"][0].cpu().tolist()
        tokens_raw = _tokenizer.convert_ids_to_tokens(input_ids)

        # Filter: keep only real sequence tokens (not special/padding)
        special = {"[CLS]", "[SEP]", "[PAD]", "<cls>", "<sep>", "<pad>"}
        filtered_tokens  = []
        filtered_scores  = []
        for tok, score in zip(tokens_raw, cls_row):
            if tok not in special and not tok.startswith("##"):
                filtered_tokens.append(tok)
                filtered_scores.append(score)

        # Normalise scores to [0, 1]
        total = sum(filtered_scores) or 1.0
        norm_scores = [round(s / total, 6) for s in filtered_scores]

        token_details = [
            {"token": t, "position": i + 1, "score": s}
            for i, (t, s) in enumerate(zip(filtered_tokens, norm_scores))
        ]

        logger.info(
            "Explainability computed for '%s': %d tokens", sequence_id, len(filtered_tokens)
        )

        return {
            "method": "attention_mean_last_layer",
            "status": "success",
            "sequence_id": sequence_id,
            "sequence_length": len(sequence),
            "tokens": filtered_tokens,
            "importance_scores": norm_scores,
            "token_details": token_details,
            "note": _DISCLAIMER,
        }

    except Exception as exc:
        logger.error("Explainability error for '%s': %s", sequence_id, exc)
        return {
            "method": "attention_mean_last_layer",
            "status": "error",
            "sequence_id": sequence_id,
            "sequence_length": len(sequence),
            "tokens": [],
            "importance_scores": [],
            "token_details": [],
            "note": f"Explainability computation failed: {exc}",
        }
