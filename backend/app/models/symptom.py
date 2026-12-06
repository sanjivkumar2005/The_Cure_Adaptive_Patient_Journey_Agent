import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, StringListType


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Symptom(Base):
    __tablename__ = "symptoms"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    patient_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    severity_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    duration: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    voice_input_used: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    language_used: Mapped[Optional[str]] = mapped_column(String(16), nullable=True, default="en")
    selected_symptoms: Mapped[Optional[list]] = mapped_column(StringListType, nullable=True, default=list)
    ai_assessment: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    reported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, nullable=False
    )


class SymptomAnalysis(Base):
    __tablename__ = "symptom_analyses"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    symptom_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("symptoms.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    agent_assessment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recommended_actions: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    urgency_level: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    recommended_specialty: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    emergency_warning: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, nullable=False
    )
