import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, SmallInteger, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ViewingStatus, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Viewing(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "viewings"

    property_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("properties.id", ondelete="CASCADE"), index=True)
    client_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), index=True)
    lead_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"))
    agent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[int] = mapped_column(SmallInteger, default=30, server_default="30")
    status: Mapped[ViewingStatus] = mapped_column(
        enum_type(ViewingStatus), default=ViewingStatus.SCHEDULED, server_default="scheduled"
    )
    notes: Mapped[str | None] = mapped_column(Text)
    feedback: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("duration_minutes > 0", name="duration_positive"),
        Index("ix_viewings_agent_scheduled", "agent_id", "scheduled_at"),
        Index("ix_viewings_scheduled_at", "scheduled_at"),
    )
