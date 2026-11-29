import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Float, Integer, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


class Sequence(Base):
    __tablename__ = "sequences"

    id:          Mapped[str]      = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    sequence_id: Mapped[str]      = mapped_column(String(255), unique=True, index=True, nullable=False)
    sequence:    Mapped[str]      = mapped_column(Text, nullable=False)
    length:      Mapped[int]      = mapped_column(Integer, nullable=False)
    gc_content:  Mapped[float]    = mapped_column(Float, nullable=False)
    created_at:  Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
