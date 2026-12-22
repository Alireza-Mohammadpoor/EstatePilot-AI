from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.api.crud import make_crud_router
from app.core.enums import LeadSource, LeadStage, ListingType
from app.core.schemas import ReadModel, partial
from app.modules.leads.models import Lead


class LeadCreate(BaseModel):
    client_id: UUID
    source: LeadSource = LeadSource.OTHER
    stage: LeadStage = LeadStage.NEW
    interested_listing_type: ListingType | None = None
    property_id: UUID | None = None
    budget_max: Decimal | None = Field(default=None, ge=0, max_digits=20, decimal_places=2)
    qualification_score: int | None = Field(default=None, ge=0, le=100)
    qualification_summary: str | None = None
    assigned_agent_id: UUID | None = None
    next_follow_up_at: datetime | None = None
    lost_reason: str | None = None


class LeadRead(LeadCreate, ReadModel):
    currency: str
    closed_at: datetime | None


def _stamp_closed(obj, data: dict, _user) -> dict:
    if "stage" in data and data["stage"] != obj.stage:
        data["closed_at"] = datetime.now(UTC) if data["stage"] in (LeadStage.WON, LeadStage.LOST) else None
    return data


router = make_crud_router(
    model=Lead, resource="leads", read_schema=LeadRead, create_schema=LeadCreate,
    update_schema=partial(LeadCreate, "LeadUpdate"), filter_fields=("stage", "source"),
    scope_field="assigned_agent_id", before_update=_stamp_closed,
)
