import uuid
from datetime import datetime
from decimal import Decimal

from geoalchemy2 import Geography
from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import LeadSource, ListingType, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Client(UUIDPKMixin, TimestampMixin, Base):
    """A person the agency deals with. One client can hold several roles (e.g. seller and buyer)."""

    __tablename__ = "clients"

    full_name: Mapped[str] = mapped_column(String(200), index=True)
    client_types: Mapped[list[str]] = mapped_column(
        ARRAY(String(16)), server_default=text("'{}'"), default=list
    )  # values of ClientType
    phone: Mapped[str | None] = mapped_column(String(32), unique=True)  # normalized E.164 (+98...)
    email: Mapped[str | None] = mapped_column(String(255))
    # Telegram identity. A bot can only message users who started it: see telegram_started_at.
    telegram_user_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger)
    telegram_username: Mapped[str | None] = mapped_column(String(64))
    telegram_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    telegram_blocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    preferred_language: Mapped[str] = mapped_column(String(8), default="fa", server_default="fa")
    source: Mapped[LeadSource | None] = mapped_column(enum_type(LeadSource))
    notes: Mapped[str | None] = mapped_column(Text)
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))

    __table_args__ = (
        Index("ix_clients_client_types", "client_types", postgresql_using="gin"),
    )


class ClientRequirement(UUIDPKMixin, TimestampMixin, Base):
    """What a buyer/tenant is looking for. Input to property matching."""

    __tablename__ = "client_requirements"

    client_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), index=True
    )
    listing_type: Mapped[ListingType] = mapped_column(enum_type(ListingType))
    property_types: Mapped[list[str]] = mapped_column(
        ARRAY(String(32)), server_default=text("'{}'"), default=list
    )
    currency: Mapped[str] = mapped_column(String(8), default="IRT", server_default="IRT")
    min_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    max_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    min_deposit: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    max_deposit: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    min_monthly_rent: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    max_monthly_rent: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    min_area_sqm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    max_area_sqm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    min_bedrooms: Mapped[int | None] = mapped_column(SmallInteger)
    cities: Mapped[list[str]] = mapped_column(
        ARRAY(String(100)), server_default=text("'{}'"), default=list
    )
    districts: Mapped[list[str]] = mapped_column(
        ARRAY(String(100)), server_default=text("'{}'"), default=list
    )
    must_have_features: Mapped[list[str]] = mapped_column(
        ARRAY(String(64)), server_default=text("'{}'"), default=list
    )
    center = mapped_column(Geography("POINT", srid=4326, spatial_index=True), nullable=True)
    radius_m: Mapped[int | None] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))

    __table_args__ = (
        CheckConstraint(
            "min_price IS NULL OR max_price IS NULL OR min_price <= max_price", name="price_range"
        ),
        CheckConstraint(
            "min_monthly_rent IS NULL OR max_monthly_rent IS NULL OR min_monthly_rent <= max_monthly_rent",
            name="rent_range",
        ),
        CheckConstraint(
            "(center IS NULL) = (radius_m IS NULL)", name="center_requires_radius"
        ),
    )
