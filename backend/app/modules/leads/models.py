import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import LeadSource, LeadStage, ListingType, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Lead(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "leads"

    client_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), index=True)
    source: Mapped[LeadSource] = mapped_column(enum_type(LeadSource), default=LeadSource.OTHER)
    stage: Mapped[LeadStage] = mapped_column(
        enum_type(LeadStage), default=LeadStage.NEW, server_default="new"
    )
    interested_listing_type: Mapped[ListingType | None] = mapped_column(enum_type(ListingType))
    property_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("properties.id", ondelete="SET NULL"))
    budget_max: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    currency: Mapped[str] = mapped_column(String(8), default="IRT", server_default="IRT")
    qualification_score: Mapped[int | None] = mapped_column(SmallInteger)  # 0-100, set by humans or AI
    qualification_summary: Mapped[str | None] = mapped_column(Text)
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    next_follow_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lost_reason: Mapped[str | None] = mapped_column(Text)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "qualification_score IS NULL OR (qualification_score BETWEEN 0 AND 100)", name="score_range"
        ),
        Index("ix_leads_stage_agent", "stage", "assigned_agent_id"),
    )
