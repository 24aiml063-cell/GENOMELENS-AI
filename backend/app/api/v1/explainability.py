"""
POST /api/v1/explainability
Attention-based token importance for a DNA sequence.
"""
from fastapi import APIRouter
from app.schemas.explainability import ExplainRequest, ExplainResponse
from app.services.explainability_service import get_token_importance
from app.services.fasta_service import validate_sequence
from fastapi import HTTPException

router = APIRouter()


@router.post(
    "/explainability",
    response_model=ExplainResponse,
    summary="Get token importance scores for a DNA sequence",
)
async def explain(request: ExplainRequest):
    """
    Returns attention-based token importance scores from DNABERT-2's last encoder layer.
    These indicate which sequence regions the model attended to.
    **They do NOT establish biological causality or clinical significance.**
    """
    rec = validate_sequence(request.sequence_id, request.sequence)
    if not rec.is_valid:
        raise HTTPException(422, detail=rec.error_message)

    result = get_token_importance(rec.sequence, rec.sequence_id)
    return result
