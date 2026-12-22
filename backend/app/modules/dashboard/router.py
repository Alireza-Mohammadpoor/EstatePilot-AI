from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select

from app.api.deps import SessionDep, require_permission
from app.core.enums import (
    DealStage,
    LeadStage,
    PendingQuestionStatus,
    PropertyStatus,
    TaskStatus,
    ViewingStatus,
)
from app.modules.ai.models import PendingQuestion
from app.modules.deals.models import Deal
from app.modules.leads.models import Lead
from app.modules.properties.models import Property
from app.modules.tasks.models import Task
from app.modules.users.models import User
from app.modules.viewings.models import Viewing

router = APIRouter()


class Summary(BaseModel):
    available_properties: int
    open_leads: int
    active_deals: int
    overdue_tasks: int
    viewings_next_7_days: int
    open_pending_questions: int


@router.get("/summary", response_model=Summary)
async def summary(session: SessionDep, user: User = Depends(require_permission("properties:read"))):
    now = datetime.now(UTC)

    async def count(model, resource: str, owner, *where) -> int:
        q = select(func.count()).select_from(model).where(*where)
        if owner is not None and not user.has_permission(f"{resource}:read_all"):
            q = q.where(owner == user.id)
        return await session.scalar(q) or 0

    return Summary(
        available_properties=await count(
            Property, "properties", None, Property.status == PropertyStatus.AVAILABLE),
        open_leads=await count(
            Lead, "leads", Lead.assigned_agent_id, Lead.stage.not_in([LeadStage.WON, LeadStage.LOST])),
        active_deals=await count(
            Deal, "deals", Deal.agent_id, Deal.stage.not_in([DealStage.COMPLETED, DealStage.CANCELLED])),
        overdue_tasks=await count(
            Task, "tasks", Task.assignee_id,
            Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]), Task.due_at < now),
        viewings_next_7_days=await count(
            Viewing, "viewings", Viewing.agent_id,
            Viewing.scheduled_at.between(now, now + timedelta(days=7)),
            Viewing.status.in_([ViewingStatus.SCHEDULED, ViewingStatus.CONFIRMED])),
        open_pending_questions=(
            await count(PendingQuestion, "ai", None, PendingQuestion.status == PendingQuestionStatus.OPEN)
            if user.has_permission("pending_questions:answer") else 0
        ),
    )
