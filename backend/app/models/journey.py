import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, String, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, StringListType


def _now() -> datetime:
    return datetime.now(timezone.utc)


class JourneyState(Base):
    __tablename__ = "journey_states"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    current_phase: Mapped[str] = mapped_column(
        String(50), default="intake", nullable=False
    )
    completed_phases: Mapped[Optional[list]] = mapped_column(StringListType, nullable=True, default=list)
    digital_twin_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    agent_context: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    last_updated: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, nullable=False
    )
