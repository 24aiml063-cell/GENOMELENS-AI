import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


class Prediction(Base):
    __tablename__ = "predictions"

    id:              Mapped[str]           = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    analysis_id:     Mapped[str]           = mapped_column(String(36), index=True, nullable=False)
    prediction_type: Mapped[str]           = mapped_column(String(50), nullable=False)   # "gene_family" | "amr"
    label:           Mapped[str]           = mapped_column(String(255), nullable=False)
    confidence:      Mapped[float]         = mapped_column(Float, nullable=True)
    model_version:   Mapped[str]           = mapped_column(String(50), nullable=True)
    created_at:      Mapped[datetime]      = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
