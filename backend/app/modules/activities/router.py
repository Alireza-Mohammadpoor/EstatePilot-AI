from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.api.crud import make_crud_router
from app.core.enums import ActivityType
from app.core.schemas import ReadModel, partial
from app.modules.activities.models import Activity


class ActivityBase(BaseModel):
    type: ActivityType
    subject: str | None = Field(default=None, max_length=300)
    body: str | None = None
    client_id: UUID | None = None
    lead_id: UUID | None = None
    deal_id: UUID | None = None
    property_id: UUID | None = None


class ActivityCreate(ActivityBase):
    @model_validator(mode="after")
    def _has_subject(self):
        if not any((self.client_id, self.lead_id, self.deal_id, self.property_id)):
            raise ValueError("Link the activity to a client, lead, deal or property")
        return self


class ActivityRead(ActivityBase, ReadModel):
    user_id: UUID | None
    occurred_at: datetime


router = make_crud_router(
    model=Activity, resource="activities", read_schema=ActivityRead, create_schema=ActivityCreate,
    update_schema=partial(ActivityBase, "ActivityUpdate"), filter_fields=("type", "client_id", "lead_id"),
    scope_field="user_id", author_owned=True, before_create=lambda data, user: {**data, "user_id": user.id},
)
