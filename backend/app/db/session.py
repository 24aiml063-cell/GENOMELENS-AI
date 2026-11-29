"""
GenomeLens AI — FastAPI database session dependency.
"""
from typing import Generator
from app.db.database import SessionLocal


def get_db() -> Generator:
    """Yield a DB session; close on exit."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
