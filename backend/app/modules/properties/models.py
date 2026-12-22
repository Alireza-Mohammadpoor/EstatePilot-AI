import uuid
from datetime import date, datetime
from decimal import Decimal

from geoalchemy2 import Geography
from sqlalchemy import (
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
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ListingType, MediaKind, PropertyStatus, PropertyType, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Property(UUIDPKMixin, TimestampMixin, Base):
    """Structured property facts. PostgreSQL is the source of truth for price and availability.

    Sale uses `sale_price`; rent uses `deposit_amount` (rahn / pre-paid deposit) and `monthly_rent` (ejare).
    """

    __tablename__ = "properties"

    code: Mapped[str] = mapped_column(String(32), unique=True)  # human-friendly listing code
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    listing_type: Mapped[ListingType] = mapped_column(enum_type(ListingType))
    property_type: Mapped[PropertyType] = mapped_column(enum_type(PropertyType))
    status: Mapped[PropertyStatus] = mapped_column(
        enum_type(PropertyStatus), default=PropertyStatus.DRAFT, server_default="draft"
    )
    currency: Mapped[str] = mapped_column(String(8), default="IRT", server_default="IRT")
    sale_price: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    deposit_amount: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    monthly_rent: Mapped[Decimal | None] = mapped_column(Numeric(20, 2))
    is_price_negotiable: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    area_sqm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    land_area_sqm: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    bedrooms: Mapped[int | None] = mapped_column(SmallInteger)
    bathrooms: Mapped[int | None] = mapped_column(SmallInteger)
    parking_spaces: Mapped[int] = mapped_column(SmallInteger, default=0, server_default="0")
    has_storage: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    has_elevator: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    floor: Mapped[int | None] = mapped_column(SmallInteger)
    total_floors: Mapped[int | None] = mapped_column(SmallInteger)
    build_year_jalali: Mapped[int | None] = mapped_column(SmallInteger)
    city: Mapped[str] = mapped_column(String(100), index=True)
    district: Mapped[str | None] = mapped_column(String(100), index=True)
    address: Mapped[str | None] = mapped_column(Text)
    location = mapped_column(Geography("POINT", srid=4326, spatial_index=True), nullable=True)
    owner_client_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("clients.id", ondelete="SET NULL"), index=True
    )
    assigned_agent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    available_from: Mapped[date | None] = mapped_column()
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "listing_type <> 'sale' OR sale_price IS NOT NULL OR status = 'draft'", name="sale_requires_price"
        ),
        CheckConstraint(
            "listing_type <> 'rent' OR monthly_rent IS NOT NULL OR deposit_amount IS NOT NULL OR status = 'draft'",
            name="rent_requires_terms",
        ),
        CheckConstraint("sale_price IS NULL OR sale_price >= 0", name="sale_price_nonneg"),
        CheckConstraint("deposit_amount IS NULL OR deposit_amount >= 0", name="deposit_nonneg"),
        CheckConstraint("monthly_rent IS NULL OR monthly_rent >= 0", name="rent_nonneg"),
        CheckConstraint("area_sqm IS NULL OR area_sqm > 0", name="area_positive"),
        Index("ix_properties_listing_status_city", "listing_type", "status", "city"),
        Index("ix_properties_sale_price", "sale_price"),
        Index("ix_properties_monthly_rent", "monthly_rent"),
    )


class PropertyMedia(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "property_media"

    property_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("properties.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[MediaKind] = mapped_column(enum_type(MediaKind), default=MediaKind.IMAGE)
    storage_key: Mapped[str] = mapped_column(String(500))
    original_filename: Mapped[str | None] = mapped_column(String(255))
    content_type: Mapped[str | None] = mapped_column(String(100))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    caption: Mapped[str | None] = mapped_column(String(300))
    sort_order: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    is_cover: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))
    # Cached Telegram file_id so media is uploaded once and re-sent by id afterwards.
    telegram_file_id: Mapped[str | None] = mapped_column(String(255))

    __table_args__ = (
        Index("uq_property_media_one_cover", "property_id", unique=True, postgresql_where=text("is_cover")),
    )


class PropertyFeature(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "property_features"

    property_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("properties.id", ondelete="CASCADE"), index=True
    )
    key: Mapped[str] = mapped_column(String(64))  # e.g. balcony, pool, central_heating
    value: Mapped[str | None] = mapped_column(String(255))

    __table_args__ = (UniqueConstraint("property_id", "key", name="uq_property_features_property_key"),)
