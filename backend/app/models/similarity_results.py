import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, Integer, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


class SimilarityResult(Base):
    __tablename__ = "similarity_results"

    id:                  Mapped[str]   = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_id:         Mapped[str]   = mapped_column(String(36), index=True, nullable=False)
    matched_sequence_id: Mapped[str]   = mapped_column(String(255), nullable=False)
    similarity_score:    Mapped[float] = mapped_column(Float, nullable=False)
    rank:                Mapped[int]   = mapped_column(Integer, nullable=False)
    created_at:          Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
