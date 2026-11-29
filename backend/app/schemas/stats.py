"""
Pydantic schema for dashboard stats.
Matches mock_service.get_dashboard_stats() return shape.
"""
from pydantic import BaseModel


class StatsResponse(BaseModel):
    status: str
    sequences_analyzed: int = 0
    total_analyses: int = 0
    gene_families_found: int = 0
    amr_detections: int = 0
