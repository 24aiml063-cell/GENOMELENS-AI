"""
GenomeLens AI — Central analysis pipeline orchestrator.
Phase 8: Persists results to PostgreSQL when a db session is supplied.
"""
import time
import uuid
from typing import Optional
from app.core.logging import get_logger
from app.services import fasta_service, dnabert_service, gene_family_service
from app.services import amr_service, faiss_service
from app.core.config import settings

logger = get_logger(__name__)


def run_full_analysis(sequence_id: str, sequence: str, db=None) -> dict:
    """
    Full pipeline: validate → embed → classify → similarity → explainability.
    If db is provided, persists sequence, analysis, and prediction records.
    Models not yet loaded return NOT CONNECTED — no fake results.
    """
    t0 = time.time()

    # 1. Validate
    record = fasta_service.validate_sequence(sequence_id, sequence)
    if not record.is_valid:
        return {
            "status": "error",
            "sequence_id": sequence_id,
            "analysis_id": None,
            "error": record.error_message,
            "gene_family": {"prediction": "NOT CONNECTED", "confidence": None, "top_classes": [], "note": ""},
            "amr":         {"prediction": "NOT CONNECTED", "confidence": None, "status": "unknown", "note": ""},
            "similarity":  {"results": [], "note": ""},
            "embedding_status": "",
            "explainability": None,
        }

    # Persist sequence record
    analysis_id = str(uuid.uuid4())
    if db is not None:
        _persist_sequence(db, record)

    # 2. Embedding
    embedding = None
    embedding_status = dnabert_service.get_status()
    if dnabert_service.is_loaded():
        t_emb = time.time()
        embedding = dnabert_service.generate_embedding(record.sequence)
        logger.info("Embedding in %.3fs", time.time() - t_emb)
        embedding_status = f"Generated — dim={len(embedding)}"

    # 3. Gene Family
    gene_result = gene_family_service.predict(embedding)

    # 4. AMR
    amr_result = amr_service.predict(embedding)

    # 5. Similarity
    similarity_results = []
    similarity_note = "FAISS index not yet built."
    if faiss_service.is_loaded() and embedding:
        similarity_results = faiss_service.search(embedding, top_k=settings.TOP_K)
        similarity_note = f"Top {settings.TOP_K} results."

    # 6. Explainability
    explain_result = None
    if dnabert_service.is_loaded() and embedding:
        from app.services.explainability_service import get_token_importance
        explain_result = get_token_importance(record.sequence, sequence_id)

    elapsed = round(time.time() - t0, 3)
    logger.info("Analysis '%s' done in %.3fs", sequence_id, elapsed)

    # 7. Persist analysis + predictions
    if db is not None:
        _persist_analysis(db, analysis_id, sequence_id, elapsed)
        _persist_predictions(db, analysis_id, gene_result, amr_result)
        _persist_similarity(db, analysis_id, similarity_results)

    return {
        "status": "success",
        "sequence_id": sequence_id,
        "analysis_id": analysis_id,
        "gene_family": gene_result,
        "amr":         amr_result,
        "similarity":  {"results": similarity_results, "note": similarity_note},
        "embedding_status": embedding_status,
        "explainability": explain_result,
    }


# ─────────────────────────────────────────────
# Persistence helpers
# ─────────────────────────────────────────────

def _persist_sequence(db, record) -> None:
    try:
        from app.models.sequences import Sequence
        from sqlalchemy.exc import IntegrityError
        seq = Sequence(
            sequence_id=record.sequence_id,
            sequence=record.sequence,
            length=record.length,
            gc_content=record.gc_content,
        )
        db.merge(seq)   # merge = insert or update
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to persist sequence: %s", exc)


def _persist_analysis(db, analysis_id: str, sequence_id: str, processing_time: float) -> None:
    try:
        from app.models.analyses import Analysis
        db.add(Analysis(
            id=analysis_id,
            sequence_id=sequence_id,
            status="success",
            processing_time=processing_time,
        ))
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to persist analysis: %s", exc)


def _persist_predictions(db, analysis_id: str, gene_result: dict, amr_result: dict) -> None:
    try:
        from app.models.predictions import Prediction
        for ptype, result in [("gene_family", gene_result), ("amr", amr_result)]:
            label = result.get("prediction", "NOT CONNECTED")
            if label not in ("NOT CONNECTED", "INFERENCE ERROR"):
                db.add(Prediction(
                    analysis_id=analysis_id,
                    prediction_type=ptype,
                    label=label,
                    confidence=result.get("confidence"),
                    model_version=result.get("note", "")[:50],
                ))
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to persist predictions: %s", exc)


def _persist_similarity(db, analysis_id: str, results: list) -> None:
    try:
        from app.models.similarity_results import SimilarityResult
        for hit in results:
            db.add(SimilarityResult(
                analysis_id=analysis_id,
                matched_sequence_id=hit.get("sequence_id", ""),
                similarity_score=hit.get("similarity_score", 0.0),
                rank=hit.get("rank", 0),
            ))
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Failed to persist similarity results: %s", exc)
