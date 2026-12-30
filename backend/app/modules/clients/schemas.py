# from datetime import datetime
# from decimal import Decimal
# from typing import Annotated
# from uuid import UUID

# from pydantic import AfterValidator, BaseModel, EmailStr, Field, model_validator, model_validator

# from app.core.enums import ClientType, LeadSource, ListingType, PropertyType
# from app.core.schemas import GeoPoint, ReadModel, partial
# from app.utils.phone import normalize_phone

# Phone = Annotated[str, AfterValidator(normalize_phone)]
# Amount = Annotated[Decimal, Field(ge=0, max_digits=20, decimal_places=2)]


# class ClientCreate(BaseModel):
#     full_name: str = Field(min_length=2, max_length=200)
#     client_types: list[ClientType] = Field(default_factory=list)
#     phone: Phone | None = None
#     email: EmailStr | None = None
#     preferred_language: str = "fa"
#     source: LeadSource | None = None
#     notes: str | None = None
#     assigned_agent_id: UUID | None = None


# ClientUpdate = partial(ClientCreate, "ClientUpdate")


# class ClientRead(ReadModel):
#     full_name: str
#     client_types: list[str]
#     phone: str | None
#     email: str | None
#     preferred_language: str
#     source: LeadSource | None
#     notes: str | None
#     assigned_agent_id: UUID | None
#     telegram_username: str | None
#     telegram_started_at: datetime | None
#     is_active: bool


# class RequirementCreate(BaseModel):
#     listing_type: ListingType
#     property_types: list[PropertyType] = Field(default_factory=list)
#     currency: str = "IRT"
#     min_price: Amount | None = None
#     max_price: Amount | None = None
#     min_deposit: Amount | None = None
#     max_deposit: Amount | None = None
#     min_monthly_rent: Amount | None = None
#     max_monthly_rent: Amount | None = None
#     min_area_sqm: Decimal | None = Field(default=None, gt=0)
#     max_area_sqm: Decimal | None = Field(default=None, gt=0)
#     min_bedrooms: int | None = Field(default=None, ge=0)
#     cities: list[str] = Field(default_factory=list)
#     districts: list[str] = Field(default_factory=list)
#     must_have_features: list[str] = Field(default_factory=list)
#     center: GeoPoint | None = None
#     radius_m: int | None = Field(default=None, ge=50, le=50000)
#     notes: str | None = None


# class RequirementRead(ReadModel):
#     client_id: UUID
#     listing_type: ListingType
#     property_types: list[str]
#     currency: str
#     min_price: Decimal | None
#     max_price: Decimal | None
#     min_deposit: Decimal | None
#     max_deposit: Decimal | None
#     min_monthly_rent: Decimal | None
#     max_monthly_rent: Decimal | None
#     min_bedrooms: int | None
#     cities: list[str]
#     districts: list[str]
#     must_have_features: list[str]
#     notes: str | None
#     is_active: bool





from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import AfterValidator, BaseModel, EmailStr, Field, model_validator

from app.core.enums import ClientType, LeadSource, ListingType, PropertyType
from app.core.schemas import GeoPoint, ReadModel, partial
from app.utils.phone import normalize_phone

Phone = Annotated[str, AfterValidator(normalize_phone)]
Amount = Annotated[Decimal, Field(ge=0, max_digits=20, decimal_places=2)]


class ClientCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    client_types: list[ClientType] = Field(default_factory=list)
    phone: Phone | None = None
    email: EmailStr | None = None
    preferred_language: str = "fa"
    source: LeadSource | None = None
    notes: str | None = None
    assigned_agent_id: UUID | None = None


ClientUpdate = partial(ClientCreate, "ClientUpdate")


class ClientRead(ReadModel):
    full_name: str
    client_types: list[str]
    phone: str | None
    email: str | None
    preferred_language: str
    source: LeadSource | None
    notes: str | None
    assigned_agent_id: UUID | None
    telegram_username: str | None
    telegram_started_at: datetime | None
    is_active: bool


class RequirementCreate(BaseModel):
    listing_type: ListingType
    property_types: list[PropertyType] = Field(default_factory=list)
    currency: str = "IRT"

    min_price: Amount | None = None
    max_price: Amount | None = None

    min_deposit: Amount | None = None
    max_deposit: Amount | None = None

    min_monthly_rent: Amount | None = None
    max_monthly_rent: Amount | None = None

    min_area_sqm: Decimal | None = Field(default=None, gt=0)
    max_area_sqm: Decimal | None = Field(default=None, gt=0)

    min_bedrooms: int | None = Field(default=None, ge=0)

    cities: list[str] = Field(default_factory=list)
    districts: list[str] = Field(default_factory=list)
    must_have_features: list[str] = Field(default_factory=list)

    center: GeoPoint | None = None
    radius_m: int | None = Field(default=None, ge=50, le=50000)

    notes: str | None = None

    @model_validator(mode="after")
    def validate_ranges(self):
        ranges = [
            ("min_area_sqm", "max_area_sqm", "Area"),
            ("min_price", "max_price", "Price"),
            ("min_deposit", "max_deposit", "Deposit"),
            ("min_monthly_rent", "max_monthly_rent", "Monthly rent"),
        ]

        for minimum_name, maximum_name, label in ranges:
            minimum = getattr(self, minimum_name)
            maximum = getattr(self, maximum_name)

            if minimum is not None and maximum is not None and minimum > maximum:
                raise ValueError(f"{label} minimum cannot exceed maximum")

        return self


class RequirementRead(ReadModel):
    client_id: UUID
    listing_type: ListingType
    property_types: list[str]
    currency: str

    min_price: Decimal | None
    max_price: Decimal | None

    min_deposit: Decimal | None
    max_deposit: Decimal | None

    min_monthly_rent: Decimal | None
    max_monthly_rent: Decimal | None

    min_area_sqm: Decimal | None
    max_area_sqm: Decimal | None

    min_bedrooms: int | None

    cities: list[str]
    districts: list[str]
    must_have_features: list[str]

    notes: str | None
    is_active: bool