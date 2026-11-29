"""
GET /api/v1/stats
Real dashboard statistics from PostgreSQL.
Falls back to zeros if DB is unavailable.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.schemas.stats import StatsResponse
from app.db.session import get_db
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/stats", response_model=StatsResponse, summary="Get dashboard statistics")
async def get_stats(db: Session = Depends(get_db)):
    """Returns real counts from the database. Returns zeros if DB unavailable."""
    try:
        from app.models.sequences import Sequence
        from app.models.analyses import Analysis
        from app.models.predictions import Prediction

        total_sequences  = db.query(Sequence).count()
        total_analyses   = db.query(Analysis).count()
        gene_families    = db.query(Prediction).filter(
            Prediction.prediction_type == "gene_family"
        ).count()
        amr_detections   = db.query(Prediction).filter(
            Prediction.prediction_type == "amr"
        ).count()

        return StatsResponse(
            status="success",
            sequences_analyzed=total_sequences,
            total_analyses=total_analyses,
            gene_families_found=gene_families,
            amr_detections=amr_detections,
        )
    except Exception as exc:
        logger.warning("Stats DB query failed: %s", exc)
        return StatsResponse(
            status="db_unavailable",
            sequences_analyzed=0,
            total_analyses=0,
            gene_families_found=0,
            amr_detections=0,
        )
