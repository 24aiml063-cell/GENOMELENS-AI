"""
GenomeLens AI — FastAPI application entry point.
Run: uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.logging import setup_logging, get_logger
from app.api.v1.router import api_router
from app.services import dnabert_service, gene_family_service, amr_service, faiss_service

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load all models and indexes at startup. Release at shutdown."""
    logger.info("GenomeLens AI backend starting — ENV=%s", settings.APP_ENV)

    # Load AI components (graceful degradation if unavailable)
    dnabert_service.load_model()
    gene_family_service.load_model()
    amr_service.load_model()
    faiss_service.load_index()

    logger.info("Startup complete.")
    yield
    logger.info("GenomeLens AI backend shutting down.")


app = FastAPI(
    title="GenomeLens AI",
    description=(
        "AI-Assisted Genomic Sequence Exploration Platform. "
        "Research and educational prototype — NOT a clinical diagnostic tool."
    ),
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(api_router)


@app.get("/health", tags=["Health"], summary="Backend health check")
async def health():
    """Returns service status and model availability."""
    return {
        "status": "ok",
        "app": "GenomeLens AI",
        "version": "0.1.0",
        "dnabert": dnabert_service.get_status(),
        "gene_family_model": "loaded" if gene_family_service.is_loaded() else "not loaded",
        "amr_model": "loaded" if amr_service.is_loaded() else "not loaded",
        "faiss_index": "loaded" if faiss_service.is_loaded() else "not loaded",
    }
