"""
Pydantic schemas for variant comparison.
Matches mock_service.compare_variants() return shape.
Extended in Phase 7 to include prediction comparison and embedding delta.
"""
from pydantic import BaseModel
from typing import List, Optional


class VariantRequest(BaseModel):
    reference_sequence: str
    mutated_sequence: str
    include_predictions: bool = False   # set True to run both seqs through models


class VariantDiff(BaseModel):
    position: int
    reference: str
    variant: str


class PredictionComparison(BaseModel):
    gene_family_ref: Optional[str] = None
    gene_family_var: Optional[str] = None
    gene_family_changed: Optional[bool] = None
    amr_ref: Optional[str] = None
    amr_var: Optional[str] = None
    amr_changed: Optional[bool] = None
    embedding_cosine_similarity: Optional[float] = None
    note: str = ""


class VariantResponse(BaseModel):
    status: str
    total_differences: int
    length_ref: int
    length_var: int
    differences: List[VariantDiff] = []
    # Legacy flat fields kept for frontend compatibility
    prediction_ref: str = "NOT CONNECTED"
    prediction_var: str = "NOT CONNECTED"
    prediction_changed: Optional[bool] = None
    # Extended Phase 7 field
    prediction_comparison: Optional[PredictionComparison] = None
    note: str = ""
