"""
GenomeLens AI — API v1 router.
Registers all endpoint modules under /api/v1.
"""
from fastapi import APIRouter
from app.api.v1 import analyze, similarity, stats, variants, explainability, reports

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(analyze.router,        tags=["Analysis"])
api_router.include_router(similarity.router,     tags=["Similarity"])
api_router.include_router(stats.router,          tags=["Stats"])
api_router.include_router(variants.router,       tags=["Variants"])
api_router.include_router(explainability.router, tags=["Explainability"])
api_router.include_router(reports.router,        tags=["Reports"])
