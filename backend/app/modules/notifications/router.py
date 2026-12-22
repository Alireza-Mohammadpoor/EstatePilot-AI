import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update

from app.api.deps import SessionDep, require_permission
from app.core.enums import NotificationType
from app.core.schemas import ReadModel
from app.modules.notifications.models import Notification
from app.modules.users.models import User

router = APIRouter()


class NotificationRead(ReadModel):
    type: NotificationType
    title: str
    body: str | None
    read_at: datetime | None


@router.get("", response_model=list[NotificationRead])
async def mine(session: SessionDep, user: User = Depends(require_permission("notifications:read"))):
    return list(await session.scalars(
        select(Notification).where(Notification.user_id == user.id)
        .order_by(Notification.created_at.desc()).limit(50)
    ))


@router.post("/{notification_id}/read", status_code=204)
async def mark_read(
    notification_id: uuid.UUID, session: SessionDep,
    user: User = Depends(require_permission("notifications:write")),
):
    result = await session.execute(
        update(Notification)
        .where(Notification.id == notification_id, Notification.user_id == user.id)
        .values(read_at=datetime.now(UTC))
    )
    if result.rowcount == 0:
        raise HTTPException(404, "Not found")
