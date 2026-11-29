import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id:              Mapped[str]           = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sequence_id:     Mapped[str]           = mapped_column(String(255), index=True, nullable=False)
    status:          Mapped[str]           = mapped_column(String(50), nullable=False)
    processing_time: Mapped[float]         = mapped_column(Float, nullable=True)
    created_at:      Mapped[datetime]      = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
