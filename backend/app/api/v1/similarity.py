"""
POST /api/v1/similarity
FAISS-based similarity search.
"""
from fastapi import APIRouter
from app.schemas.similarity import SimilarityRequest, SimilarityResponse
from app.services import dnabert_service, faiss_service
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.post("/similarity", response_model=SimilarityResponse, summary="Find similar DNA sequences")
async def similarity_search(request: SimilarityRequest):
    """
    Generate embedding for the query sequence and search the FAISS index.
    Returns top-K similar sequences. Similarity is numerical embedding closeness,
    not biological equivalence.
    """
    note = ""
    results = []

    if not dnabert_service.is_loaded():
        note = "DNABERT-2 not available. Cannot generate query embedding."
    elif not faiss_service.is_loaded():
        note = "FAISS index not yet built. Similarity search unavailable."
    else:
        embedding = dnabert_service.generate_embedding(request.sequence)
        raw = faiss_service.search(embedding, top_k=settings.TOP_K)
        results = raw
        note = f"Top {settings.TOP_K} results. Scores reflect embedding-space distance."

    return SimilarityResponse(
        status="success" if results else "unavailable",
        query_sequence_id=request.sequence_id,
        results=results,
        note=note,
    )
