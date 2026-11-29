"""
GET /api/v1/reports/{analysis_id}
Generate and return a downloadable PDF analysis report.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.services.report_service import generate_pdf
from app.core.logging import get_logger
import io

logger = get_logger(__name__)
router = APIRouter()


@router.get(
    "/reports/{analysis_id}",
    summary="Download PDF analysis report",
    response_class=StreamingResponse,
)
async def get_report(analysis_id: str, db: Session = Depends(get_db)):
    """
    Generate a PDF report for a completed analysis.
    Returns 404 if the analysis_id is not found in the database.
    """
    try:
        from app.models.analyses import Analysis
        from app.models.predictions import Prediction
        from app.models.sequences import Sequence
        from app.models.similarity_results import SimilarityResult

        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if analysis is None:
            raise HTTPException(status_code=404, detail=f"Analysis '{analysis_id}' not found.")

        seq = db.query(Sequence).filter(
            Sequence.sequence_id == analysis.sequence_id
        ).first()

        predictions = db.query(Prediction).filter(
            Prediction.analysis_id == analysis_id
        ).all()

        sim_results = db.query(SimilarityResult).filter(
            SimilarityResult.analysis_id == analysis_id
        ).order_by(SimilarityResult.rank).all()

        # Build data dict matching report_service expectations
        gf_pred  = next((p for p in predictions if p.prediction_type == "gene_family"), None)
        amr_pred = next((p for p in predictions if p.prediction_type == "amr"), None)

        analysis_data = {
            "sequence_id": analysis.sequence_id,
            "sequence_metadata": {
                "length":           seq.length      if seq else 0,
                "gc_content":       seq.gc_content  if seq else 0.0,
                "nucleotide_counts": {},
            },
            "gene_family": {
                "prediction": gf_pred.label       if gf_pred else "NOT CONNECTED",
                "confidence": gf_pred.confidence  if gf_pred else None,
                "note":       "",
            },
            "amr": {
                "prediction": amr_pred.label      if amr_pred else "NOT CONNECTED",
                "confidence": amr_pred.confidence if amr_pred else None,
                "status":     "unknown",
                "note":       "",
            },
            "similarity": {
                "results": [
                    {
                        "rank":             r.rank,
                        "sequence_id":      r.matched_sequence_id,
                        "similarity_score": r.similarity_score,
                        "annotation":       None,
                    }
                    for r in sim_results
                ],
            },
            "explainability": None,
            "embedding_status": "—",
        }

        pdf_bytes = generate_pdf(analysis_data)
        filename  = f"genomelens_report_{analysis.sequence_id}.pdf"

        logger.info("Report generated for analysis '%s'", analysis_id)
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Report generation failed for '%s': %s", analysis_id, exc)
        raise HTTPException(status_code=503, detail="Report generation failed. Please try again.")
