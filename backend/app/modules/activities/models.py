import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ActivityType, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Activity(UUIDPKMixin, TimestampMixin, Base):
    """CRM interaction history entry (call, note, message, status change, AI summary...)."""

    __tablename__ = "activities"

    type: Mapped[ActivityType] = mapped_column(enum_type(ActivityType))
    subject: Mapped[str | None] = mapped_column(String(300))
    body: Mapped[str | None] = mapped_column(Text)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    client_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    lead_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"))
    deal_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("deals.id", ondelete="CASCADE"))
    property_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("properties.id", ondelete="SET NULL"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    meta: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB)

    __table_args__ = (
        CheckConstraint(
            "client_id IS NOT NULL OR lead_id IS NOT NULL OR deal_id IS NOT NULL OR property_id IS NOT NULL",
            name="has_subject",
        ),
        Index("ix_activities_client_occurred", "client_id", "occurred_at"),
        Index("ix_activities_lead_occurred", "lead_id", "occurred_at"),
        Index("ix_activities_deal_id", "deal_id"),
    )
