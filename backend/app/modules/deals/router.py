from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, Field

from app.api.crud import make_crud_router
from app.core.enums import DealStage, ListingType
from app.core.schemas import ReadModel, partial
from app.modules.deals.models import Deal

Amount = Annotated[Decimal, Field(ge=0, max_digits=20, decimal_places=2)]


class DealCreate(BaseModel):
    property_id: UUID
    client_id: UUID
    lead_id: UUID | None = None
    agent_id: UUID | None = None
    deal_type: ListingType
    stage: DealStage = DealStage.NEGOTIATION
    agreed_price: Amount | None = None
    agreed_deposit: Amount | None = None
    agreed_monthly_rent: Amount | None = None
    commission_amount: Amount | None = None
    expected_close_date: date | None = None
    cancel_reason: str | None = None


class DealRead(DealCreate, ReadModel):
    currency: str
    closed_at: datetime | None


def _stamp_closed(obj, data: dict, _user) -> dict:
    # TODO: enforce allowed stage transitions and update property status on completion.
    if "stage" in data and data["stage"] != obj.stage:
        closed = data["stage"] in (DealStage.COMPLETED, DealStage.CANCELLED)
        data["closed_at"] = datetime.now(UTC) if closed else None
    return data


router = make_crud_router(
    model=Deal, resource="deals", read_schema=DealRead, create_schema=DealCreate,
    update_schema=partial(DealCreate, "DealUpdate"), filter_fields=("stage", "deal_type"),
    scope_field="agent_id", before_update=_stamp_closed,
)
