from datetime import date
from decimal import Decimal
from uuid import UUID

from geoalchemy2.elements import WKBElement
from geoalchemy2.shape import to_shape
from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.enums import ListingType, PropertyStatus, PropertyType
from app.core.schemas import GeoPoint, ReadModel, partial

Money = Field(default=None, ge=0, max_digits=20, decimal_places=2)


class PropertyBase(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    title: str = Field(min_length=3, max_length=200)
    description: str | None = None
    listing_type: ListingType
    property_type: PropertyType
    status: PropertyStatus = PropertyStatus.DRAFT
    currency: str = "IRT"
    sale_price: Decimal | None = Money
    deposit_amount: Decimal | None = Money
    monthly_rent: Decimal | None = Money
    is_price_negotiable: bool = True
    area_sqm: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    bedrooms: int | None = Field(default=None, ge=0, le=50)
    bathrooms: int | None = Field(default=None, ge=0, le=50)
    parking_spaces: int = Field(default=0, ge=0)
    has_storage: bool = False
    has_elevator: bool = False
    floor: int | None = None
    total_floors: int | None = None
    build_year_jalali: int | None = Field(default=None, ge=1250, le=1500)
    city: str = Field(min_length=1, max_length=100)
    district: str | None = None
    address: str | None = None
    location: GeoPoint | None = None
    owner_client_id: UUID | None = None
    assigned_agent_id: UUID | None = None
    available_from: date | None = None


class PropertyCreate(PropertyBase):
    @model_validator(mode="after")
    def _terms_match_listing(self):
        if self.status != PropertyStatus.DRAFT:
            if self.listing_type == ListingType.SALE and self.sale_price is None:
                raise ValueError("A sale listing needs sale_price")
            if self.listing_type == ListingType.RENT and self.monthly_rent is None and self.deposit_amount is None:
                raise ValueError("A rental listing needs deposit_amount and/or monthly_rent")
        return self


PropertyUpdate = partial(PropertyBase, "PropertyUpdate")


class PropertyRead(PropertyBase, ReadModel):
    @field_validator("location", mode="before")
    @classmethod
    def _from_wkb(cls, value):
        if isinstance(value, WKBElement):
            point = to_shape(value)
            return GeoPoint(latitude=point.y, longitude=point.x)
        return value
