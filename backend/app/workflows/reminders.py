from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import NotificationType, ReminderChannel, ReminderStatus
from app.integrations.telegram.gateway import TelegramGateway
from app.integrations.telegram.service import notify_user
from app.modules.tasks.models import Reminder
from app.modules.users.models import User


async def dispatch_due_reminders(session: AsyncSession, gateway: TelegramGateway, limit: int = 100) -> int:
    """Turn due reminders into notifications. Row locks prevent double delivery."""
    reminders = list(await session.scalars(
        select(Reminder)
        .where(Reminder.status == ReminderStatus.PENDING, Reminder.remind_at <= datetime.now(UTC))
        .order_by(Reminder.remind_at).limit(limit).with_for_update(skip_locked=True)
    ))
    for reminder in reminders:
        user = await session.get(User, reminder.user_id)
        if user is None or not user.is_active:
            reminder.status = ReminderStatus.CANCELLED
            continue
        target = gateway if reminder.channel == ReminderChannel.TELEGRAM else TelegramGateway(None)
        await notify_user(session, target, user, type=NotificationType.TASK_DUE, title=reminder.message)
        reminder.status = ReminderStatus.SENT
        reminder.sent_at = datetime.now(UTC)
    return len(reminders)
