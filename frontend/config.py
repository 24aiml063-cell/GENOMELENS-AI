"""
GenomeLens AI — Central configuration
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Backend connection
BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")

# "demo" = mock data only, "live" = real FastAPI backend
APP_MODE: str = os.getenv("APP_MODE", "demo")

# App metadata
APP_NAME = "GenomeLens AI"
APP_SUBTITLE = "AI-Assisted Genomic Sequence Exploration"
APP_VERSION = "0.1.0 — Foundation Stage"
DISCLAIMER = (
    "GenomeLens AI is intended for research and educational purposes "
    "and is not a clinical diagnostic or medical decision-support system."
)

# Accepted FASTA upload extensions
ALLOWED_EXTENSIONS = [".fasta", ".fa", ".txt"]
