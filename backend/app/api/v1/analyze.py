"""
POST /api/v1/analyze
Full analysis pipeline with optional DB persistence.
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.schemas.sequence import AnalyzeRequest
from app.schemas.analysis import AnalyzeResponse
from app.services.analysis_service import run_full_analysis
from app.db.session import get_db
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse, summary="Run full DNA sequence analysis")
async def analyze(request: AnalyzeRequest, db: Session = Depends(get_db)):
    """
    Accept a DNA sequence and run the complete GenomeLens AI pipeline.
    Results are persisted to the database when available.
    Models not yet integrated return 'NOT CONNECTED' — never fabricated values.
    """
    logger.info("Analyze: id='%s' len=%d", request.sequence_id, len(request.sequence))
    try:
        result = run_full_analysis(request.sequence_id, request.sequence, db=db)
    except Exception:
        # DB might be unavailable — run without persistence
        logger.warning("DB unavailable for analysis '%s' — running without persistence", request.sequence_id)
        result = run_full_analysis(request.sequence_id, request.sequence, db=None)

    if result.get("status") == "error":
        raise HTTPException(status_code=422, detail=result.get("error", "Validation failed"))

    return result
