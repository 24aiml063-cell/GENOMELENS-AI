"""
Pydantic schemas for similarity search.
Matches mock_service.get_similarity_results() return shape.
"""
from pydantic import BaseModel
from typing import List, Optional, Any


class SimilarityRequest(BaseModel):
    sequence_id: str
    sequence: str


class SimilarityHit(BaseModel):
    rank: int
    sequence_id: str
    similarity_score: float
    annotation: Optional[str] = None
    metadata: dict = {}


class SimilarityResponse(BaseModel):
    status: str
    query_sequence_id: str
    results: List[SimilarityHit] = []
    note: str = ""
