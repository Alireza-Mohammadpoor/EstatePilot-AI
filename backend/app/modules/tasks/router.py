from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, Field

from app.api.access import require_access
from app.api.crud import make_crud_router
from app.api.deps import SessionDep, require_permission
from app.core.enums import ReminderChannel, ReminderStatus, TaskPriority, TaskStatus
from app.core.schemas import ReadModel, partial
from app.modules.tasks.models import Reminder, Task
from app.modules.users.models import User


class TaskCreate(BaseModel):
    title: str = Field(min_length=2, max_length=300)
    description: str | None = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee_id: UUID | None = None
    due_at: datetime | None = None
    client_id: UUID | None = None
    lead_id: UUID | None = None
    deal_id: UUID | None = None
    property_id: UUID | None = None


class TaskRead(TaskCreate, ReadModel):
    created_by_id: UUID | None
    completed_at: datetime | None


class ReminderCreate(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    remind_at: AwareDatetime
    channel: ReminderChannel = ReminderChannel.IN_APP
    task_id: UUID | None = None


class ReminderRead(ReminderCreate, ReadModel):
    status: ReminderStatus


def _stamp_completed(obj, data: dict, _user) -> dict:
    if "status" in data and data["status"] != obj.status:
        data["completed_at"] = datetime.now(UTC) if data["status"] == TaskStatus.DONE else None
    return data


reminders_router = APIRouter()


@reminders_router.post("", response_model=ReminderRead, status_code=201)
async def create_reminder(
    payload: ReminderCreate, session: SessionDep, user: User = Depends(require_permission("tasks:write"))
):
    if payload.task_id is not None:
        await require_access(session, user, Task, payload.task_id)
    reminder = Reminder(**payload.model_dump(), user_id=user.id)
    session.add(reminder)
    await session.flush()
    await session.refresh(reminder)
    return reminder


router = make_crud_router(
    model=Task, resource="tasks", read_schema=TaskRead, create_schema=TaskCreate,
    update_schema=partial(TaskCreate, "TaskUpdate"), filter_fields=("status", "priority"),
    search_fields=("title",), scope_field="assignee_id",
    before_create=lambda data, user: {**data, "created_by_id": user.id}, before_update=_stamp_completed,
)
