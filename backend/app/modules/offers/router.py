from datetime import datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, model_validator

from app.api.crud import make_crud_router
from app.core.enums import OfferStatus
from app.core.schemas import ReadModel, partial
from app.modules.offers.models import Offer

Amount = Annotated[Decimal, Field(ge=0, max_digits=20, decimal_places=2)]


class OfferBase(BaseModel):
    property_id: UUID
    client_id: UUID
    deal_id: UUID | None = None
    parent_offer_id: UUID | None = None
    status: OfferStatus = OfferStatus.DRAFT
    offered_price: Amount | None = None
    offered_deposit: Amount | None = None
    offered_monthly_rent: Amount | None = None
    expires_at: datetime | None = None
    notes: str | None = None


class OfferCreate(OfferBase):
    @model_validator(mode="after")
    def _has_amount(self):
        if self.offered_price is None and self.offered_deposit is None and self.offered_monthly_rent is None:
            raise ValueError("An offer needs at least one amount")
        return self


class OfferRead(OfferBase, ReadModel):
    currency: str
    created_by_id: UUID | None


def _not_own_parent(obj, data: dict, _user) -> dict:
    if data.get("parent_offer_id") == obj.id:
        raise HTTPException(422, "An offer cannot counter itself")
    return data


router = make_crud_router(
    model=Offer, resource="offers", read_schema=OfferRead, create_schema=OfferCreate,
    update_schema=partial(OfferBase, "OfferUpdate"), filter_fields=("status",),
    scope_field="created_by_id", author_owned=True, before_create=lambda data, user: {**data, "created_by_id": user.id},
    before_update=_not_own_parent,
)
