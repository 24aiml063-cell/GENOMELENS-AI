"""
POST /api/v1/variants/compare
Positional diff + optional prediction comparison via DNABERT-2.
NOT pathogenicity assessment.
"""
from fastapi import APIRouter, HTTPException
from app.schemas.variant import VariantRequest, VariantResponse
from app.services.variant_service import compare
from app.services.fasta_service import validate_sequence
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post(
    "/variants/compare",
    response_model=VariantResponse,
    summary="Compare two DNA sequences",
)
async def compare_variants(request: VariantRequest):
    """
    Compare reference and mutated sequences position by position.
    Set `include_predictions=true` to also compare DNABERT-2 model predictions.

    **This is NOT pathogenicity assessment or clinical variant interpretation.**
    """
    ref_rec = validate_sequence("reference", request.reference_sequence)
    var_rec = validate_sequence("mutated",   request.mutated_sequence)

    if not ref_rec.is_valid:
        raise HTTPException(422, f"Reference sequence invalid: {ref_rec.error_message}")
    if not var_rec.is_valid:
        raise HTTPException(422, f"Mutated sequence invalid: {var_rec.error_message}")

    result = compare(ref_rec.sequence, var_rec.sequence, request.include_predictions)
    return result
