"""Pydantic schemas for explainability endpoint."""
from pydantic import BaseModel
from typing import List, Optional


class ExplainRequest(BaseModel):
    sequence_id: str
    sequence: str


class TokenImportance(BaseModel):
    token: str
    position: int
    score: float


class ExplainResponse(BaseModel):
    method: str
    status: str                          # "success" | "model_not_loaded"
    sequence_id: str = ""
    sequence_length: Optional[int] = None
    tokens: List[str] = []
    importance_scores: List[float] = []
    token_details: List[TokenImportance] = []
    note: str = ""
