import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import OfferStatus, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Offer(UUIDPKMixin, TimestampMixin, Base):
    """An offer (or counter-offer, linked by parent_offer_id) on a property."""

    __tablename__ = "offers"

    property_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("properties.id", ondelete="CASCADE"), index=True)
    client_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), index=True)
    deal_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("deals.id", ondelete="SET NULL"), index=True)
    parent_offer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("offers.id", ondelete="SET NULL"))
    created_by_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[OfferStatus] = mapped_column(
        enum_type(OfferStatus), default=OfferStatus.DRAFT, server_default="draft"
    )
    currency: Mapped[str] = mapped_column(String(8), default="IRT", server_default="IRT")
    offered_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))  # sale
    offered_deposit: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))  # rent: rahn
    offered_monthly_rent: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))  # rent: ejare
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        CheckConstraint(
            "offered_price IS NOT NULL OR offered_deposit IS NOT NULL OR offered_monthly_rent IS NOT NULL",
            name="has_amount",
        ),
    )
