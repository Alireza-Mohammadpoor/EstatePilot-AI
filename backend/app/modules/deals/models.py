import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import DealStage, ListingType, ParticipantRole, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Deal(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "deals"

    property_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("properties.id", ondelete="RESTRICT"), index=True)
    client_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("clients.id", ondelete="RESTRICT"), index=True)
    lead_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("leads.id", ondelete="SET NULL"))
    agent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    deal_type: Mapped[ListingType] = mapped_column(enum_type(ListingType))
    stage: Mapped[DealStage] = mapped_column(
        enum_type(DealStage), default=DealStage.NEGOTIATION, server_default="negotiation"
    )
    currency: Mapped[str] = mapped_column(String(8), default="IRT", server_default="IRT")
    agreed_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    agreed_deposit: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    agreed_monthly_rent: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    commission_amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    expected_close_date: Mapped[date | None] = mapped_column()
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_reason: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint("commission_amount IS NULL OR commission_amount >= 0", name="commission_nonneg"),
        Index("ix_deals_stage", "stage"),
    )


class DealParticipant(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "deal_participants"

    deal_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("deals.id", ondelete="CASCADE"), index=True)
    client_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"))
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    role: Mapped[ParticipantRole] = mapped_column(enum_type(ParticipantRole))
    commission_share_percent: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))

    __table_args__ = (
        CheckConstraint(
            "(client_id IS NOT NULL) <> (user_id IS NOT NULL)", name="exactly_one_party"
        ),
        CheckConstraint(
            "commission_share_percent IS NULL OR (commission_share_percent BETWEEN 0 AND 100)",
            name="share_range",
        ),
        UniqueConstraint("deal_id", "client_id", "role", name="uq_deal_participants_client_role"),
        UniqueConstraint("deal_id", "user_id", "role", name="uq_deal_participants_user_role"),
    )
