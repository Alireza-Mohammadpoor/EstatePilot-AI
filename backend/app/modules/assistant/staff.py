"""What staff can do from their private chat with the bot."""

import html
import logging
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.enums import ConversationStatus, PendingQuestionStatus, SenderType
from app.db.session import get_session_factory
from app.integrations.telegram.gateway import TelegramGateway, TelegramNotConfigured, TelegramUnreachable
from app.integrations.telegram.service import send_to_conversation
from app.modules.ai.models import PendingQuestion
from app.modules.assistant.models import StaffMessage
from app.modules.clients.models import Client
from app.modules.conversations.models import Conversation
from app.modules.users.models import User

logger = logging.getLogger(__name__)

HELP = (
    "روی پیام مربوط به مشتری Reply بزنید:\n"
    "• متن: برای مشتری ارسال می‌شود و دستیار خاموش می‌ماند.\n"
    "• /take: گفتگو را برمی‌دارید (دستیار خاموش می‌شود).\n"
    "• /release: گفتگو به دستیار برمی‌گردد.\n"
    "• /close: گفتگو بسته می‌شود.\n"
    "/pending گفتگوهای در انتظار را نشان می‌دهد."
)


async def _staff_user(session: AsyncSession, telegram_id: int) -> User | None:
    return await session.scalar(select(User).where(User.telegram_user_id == telegram_id, User.is_active))


async def is_staff(telegram_id: int) -> bool:
    if telegram_id == get_settings().manager_telegram_id:
        return True
    async with get_session_factory()() as session:
        user = await _staff_user(session, telegram_id)
        return user is not None and (user.is_superuser or user.has_permission("conversations:write"))


def _may_access(telegram_id: int, user: User | None, conversation: Conversation) -> bool:
    if telegram_id == get_settings().manager_telegram_id:
        return True
    return user is not None and (
        user.has_permission("conversations:read_all") or conversation.assigned_user_id == user.id
    )


async def _close_questions(session, conversation: Conversation, answer: str, user: User | None) -> None:
    rows = await session.scalars(select(PendingQuestion).where(
        PendingQuestion.conversation_id == conversation.id, PendingQuestion.status == PendingQuestionStatus.OPEN
    ))
    for question in rows:
        question.status, question.answer = PendingQuestionStatus.ANSWERED, answer
        question.answered_at = datetime.now(UTC)
        question.answered_by_id = user.id if user else None


async def _pending(gateway: TelegramGateway, telegram_id: int) -> list[str]:
    async with get_session_factory()() as session:
        user = await _staff_user(session, telegram_id)
        rows = await session.execute(
            select(Conversation, Client.full_name).outerjoin(Client, Client.id == Conversation.client_id)
            .where(Conversation.status == ConversationStatus.ESCALATED)
            .order_by(Conversation.last_message_at).limit(10)
        )
        visible = [(c, name) for c, name in rows if _may_access(telegram_id, user, c)]
        for conversation, name in visible:
            message_id = await gateway.send_text(telegram_id, f"در انتظار پاسخ (روی همین پیام Reply بزنید)\n"
                                                 f"مشتری: {html.escape(name or 'نامشخص')}")
            session.add(StaffMessage(chat_id=telegram_id, message_id=message_id, conversation_id=conversation.id))
        await session.commit()
    return [] if visible else ["گفتگوی در انتظاری وجود ندارد."]


async def handle(
    gateway: TelegramGateway, *, telegram_id: int, text: str | None, reply_to_id: int | None
) -> list[str]:
    """Returns what to tell the staff member (plain text)."""
    command = text.split()[0].split("@")[0] if text and text.startswith("/") else None
    if command == "/pending":
        return await _pending(gateway, telegram_id)
    if reply_to_id is None or command not in (None, "/take", "/release", "/close"):
        return [HELP]
    async with get_session_factory()() as session:
        conversation_id = await session.scalar(select(StaffMessage.conversation_id).where(
            StaffMessage.chat_id == telegram_id, StaffMessage.message_id == reply_to_id
        ))
        if conversation_id is None:
            return ["این پیام به گفتگویی وصل نیست. روی خود پیام اعلان Reply بزنید."]
        conversation = await session.get(Conversation, conversation_id, with_for_update=True)
        user = await _staff_user(session, telegram_id)
        if not _may_access(telegram_id, user, conversation):
            return ["اجازه دسترسی به این گفتگو را ندارید."]
        if command in ("/release", "/close"):
            conversation.ai_enabled = command == "/release"
            conversation.status = ConversationStatus.OPEN if command == "/release" else ConversationStatus.CLOSED
            await session.commit()
            return ["گفتگو به دستیار برگشت." if command == "/release" else "گفتگو بسته شد."]
        if command is None:
            if not text:
                return ["فعلاً فقط پاسخ متنی پشتیبانی می‌شود."]
            try:
                await send_to_conversation(
                    session, gateway, conversation, text,
                    sender_type=SenderType.EMPLOYEE, sender_user_id=user.id if user else None,
                )
            except (TelegramUnreachable, TelegramNotConfigured) as exc:
                logger.warning("Staff reply to conversation %s was not delivered: %s", conversation.id, exc)
                return ["پیام برای مشتری ارسال نشد. کمی بعد دوباره Reply بزنید."]
            await _close_questions(session, conversation, text, user)
        conversation.ai_enabled = False
        conversation.status = ConversationStatus.ESCALATED
        if user and conversation.assigned_user_id is None:
            conversation.assigned_user_id = user.id
        await session.commit()
    return ["ارسال شد. برای برگرداندن گفتگو به دستیار /release را Reply کنید." if command is None
            else "گفتگو را برداشتید."]
