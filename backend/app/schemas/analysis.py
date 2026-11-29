"""
Pydantic schemas for analysis response.
Matches the dict structure returned by mock_service.run_analysis().
"""
from pydantic import BaseModel
from typing import Optional, List, Any


class GeneFamilyResult(BaseModel):
    prediction: str          # label or "NOT CONNECTED"
    confidence: Optional[float] = None
    top_classes: List[Any] = []
    note: str = ""


class AMRResult(BaseModel):
    prediction: str
    confidence: Optional[float] = None
    status: str = "unknown"  # "detected" | "not_detected" | "unknown"
    note: str = ""


class SimilarityInline(BaseModel):
    results: List[Any] = []
    note: str = ""


class EmbeddingInfo(BaseModel):
    dimension: Optional[int] = None
    status: str = ""


class AnalyzeResponse(BaseModel):
    status: str                        # "success" | "partial" | "demo"
    sequence_id: str
    analysis_id: Optional[str] = None  # DB analysis UUID for report retrieval
    gene_family: GeneFamilyResult
    amr: AMRResult
    similarity: SimilarityInline
    embedding_status: str = ""
    explainability: Optional[Any] = None   # ExplainResponse dict when available
