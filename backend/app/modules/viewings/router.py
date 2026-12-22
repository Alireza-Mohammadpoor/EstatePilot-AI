from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.api.crud import make_crud_router
from app.core.enums import ViewingStatus
from app.core.schemas import ReadModel, partial
from app.modules.viewings.models import Viewing


class ViewingCreate(BaseModel):
    property_id: UUID
    client_id: UUID
    lead_id: UUID | None = None
    agent_id: UUID | None = None
    scheduled_at: datetime
    duration_minutes: int = Field(default=30, gt=0, le=480)
    status: ViewingStatus = ViewingStatus.SCHEDULED
    notes: str | None = None
    feedback: str | None = None


class ViewingRead(ViewingCreate, ReadModel):
    pass


# TODO: reject overlapping viewings for the same agent/property.
router = make_crud_router(
    model=Viewing, resource="viewings", read_schema=ViewingRead, create_schema=ViewingCreate,
    update_schema=partial(ViewingCreate, "ViewingUpdate"), filter_fields=("status",), scope_field="agent_id",
)
