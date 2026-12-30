"""Outgoing messaging, property sharing, staff notifications and escalation."""

import html
import logging
import uuid
from datetime import UTC, datetime
from decimal import Decimal

from aiogram.types import FSInputFile
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.enums import (
    ContentType,
    ConversationStatus,
    ListingType,
    MediaKind,
    MessageDirection,
    NotificationType,
    SenderType,
)
from app.integrations.storage.local import LocalStorage
from app.integrations.telegram.gateway import TelegramGateway, TelegramUnreachable
from app.modules.assistant.models import StaffMessage
from app.modules.clients.models import Client
from app.modules.conversations.models import Conversation
from app.modules.messages.models import Message
from app.modules.notifications.models import Notification
from app.modules.properties.models import Property, PropertyMedia
from app.modules.users.models import Role, User

logger = logging.getLogger(__name__)


def ensure_reachable(client: Client) -> int:
    """A bot cannot open a private chat: the user must have started it first."""
    if client.telegram_chat_id is None or client.telegram_started_at is None:
        raise TelegramUnreachable("Client has never started the bot")
    if client.telegram_blocked_at is not None:
        raise TelegramUnreachable("Client has blocked the bot")
    return client.telegram_chat_id


def _record(session, conversation: Conversation, text: str, message_id: int, sender_type: SenderType,
            sender_user_id: uuid.UUID | None, content_type: ContentType = ContentType.TEXT) -> Message:
    message = Message(
        conversation_id=conversation.id, direction=MessageDirection.OUTBOUND, sender_type=sender_type,
        sender_user_id=sender_user_id, content=text, content_type=content_type,
        external_message_id=message_id,
    )
    conversation.last_message_at = datetime.now(UTC)
    session.add(message)
    return message


async def send_to_conversation(
    session: AsyncSession, gateway: TelegramGateway, conversation: Conversation, text: str, *,
    sender_type: SenderType, sender_user_id: uuid.UUID | None = None,
) -> Message:
    # A conversation only exists because the user wrote to the bot first.
    message_id = await gateway.send_text(conversation.external_chat_id, html.escape(text))
    message = _record(session, conversation, text, message_id, sender_type, sender_user_id)
    await session.flush()
    await session.refresh(message)
    return message


def _money(value: Decimal) -> str:
    return f"{value:,.0f}".translate(str.maketrans("0123456789,", "۰۱۲۳۴۵۶۷۸۹٬"))


def property_card(prop: Property) -> str:
    """Persian summary built only from structured database facts."""
    unit = {"IRT": "تومان", "IRR": "ریال", "USD": "دلار", "AED": "درهم", "EUR": "یورو"}.get(prop.currency)
    unit = unit or html.escape(prop.currency)
    lines = [f"<b>{html.escape(prop.title[:200])}</b>", f"کد ملک: {html.escape(prop.code)}"]
    place = "، ".join(filter(None, [prop.city, prop.district]))
    lines.append(f"موقعیت: {html.escape(place)}")
    if prop.area_sqm:
        lines.append(f"متراژ: {_money(prop.area_sqm)} متر")
    if prop.bedrooms is not None:
        lines.append(f"تعداد خواب: {_money(Decimal(prop.bedrooms))}")
    if prop.listing_type == ListingType.SALE:
        if prop.sale_price is not None:
            lines.append(f"قیمت: {_money(prop.sale_price)} {unit}")
    else:
        if prop.deposit_amount is not None:
            lines.append(f"رهن: {_money(prop.deposit_amount)} {unit}")
        if prop.monthly_rent is not None:
            lines.append(f"اجاره ماهانه: {_money(prop.monthly_rent)} {unit}")
    return "\n".join(lines)


async def send_property(
    session: AsyncSession, gateway: TelegramGateway, conversation: Conversation, client: Client,
    prop: Property, *, sender_user_id: uuid.UUID | None = None,
) -> None:
    chat_id = ensure_reachable(client)
    caption = property_card(prop)
    cover = await session.scalar(
        select(PropertyMedia).where(PropertyMedia.property_id == prop.id, PropertyMedia.kind == MediaKind.IMAGE)
        .order_by(PropertyMedia.is_cover.desc(), PropertyMedia.sort_order).limit(1)
    )
    if cover is None:
        message_id = await gateway.send_text(chat_id, caption)
        _record(session, conversation, caption, message_id, SenderType.EMPLOYEE, sender_user_id)
        return
    photo = cover.telegram_file_id or FSInputFile(LocalStorage().path(cover.storage_key))
    message_id, file_id = await gateway.send_photo(chat_id, photo, caption[:1024])
    cover.telegram_file_id = file_id
    _record(session, conversation, caption, message_id, SenderType.EMPLOYEE, sender_user_id, ContentType.PHOTO)


async def notify_user(
    session: AsyncSession, gateway: TelegramGateway, user: User, *, type: NotificationType,
    title: str, body: str | None = None, entity_type: str | None = None, entity_id: uuid.UUID | None = None,
) -> Notification:
    """Always stored in-app; also pushed to Telegram if the employee started the bot."""
    notification = Notification(
        user_id=user.id, type=type, title=title, body=body, entity_type=entity_type, entity_id=entity_id
    )
    session.add(notification)
    if gateway.bot is not None and user.telegram_chat_id:
        try:
            message_id = await gateway.send_text(user.telegram_chat_id, html.escape(f"{title}\n{body or ''}".strip()))
            notification.delivered_telegram_at = datetime.now(UTC)
            if entity_type == "conversation":  # so that replying to this message reaches the customer
                session.add(StaffMessage(chat_id=user.telegram_chat_id, message_id=message_id,
                                         conversation_id=entity_id))
        except TelegramUnreachable:
            pass  # the in-app notification remains
    return notification


async def alert_staff(
    session: AsyncSession, gateway: TelegramGateway, conversation: Conversation, body: str, *,
    title: str = "گفتگوی نیازمند پیگیری",
) -> None:
    """Notify the assigned employee (or managers and admins) and the configured Telegram manager.

    Does not change who is answering the conversation: use `escalate` for that.
    """
    if conversation.assigned_user_id:
        recipients = [await session.get(User, conversation.assigned_user_id)]
    else:
        recipients = list(await session.scalars(
            select(User).where(or_(User.is_superuser, User.roles.any(Role.name == "manager")), User.is_active)
        ))
    body = f"{body}\nبرای پاسخ به مشتری، روی همین پیام Reply بزنید."[:3800]
    notified: set[int] = set()
    for user in filter(None, recipients):
        await notify_user(
            session, gateway, user, type=NotificationType.ESCALATION, title=title,
            body=body, entity_type="conversation", entity_id=conversation.id,
        )
        notified.add(user.telegram_chat_id)
    manager_id = get_settings().manager_telegram_id
    if manager_id is None or manager_id in notified or gateway.bot is None:
        return
    try:
        message_id = await gateway.send_text(manager_id, html.escape(f"{title}\n{body}"))
    except TelegramUnreachable as exc:
        logger.warning("Manager was not notified about conversation %s: %s", conversation.id, exc)
        return
    session.add(StaffMessage(chat_id=manager_id, message_id=message_id, conversation_id=conversation.id))


async def escalate(
    session: AsyncSession, gateway: TelegramGateway, conversation: Conversation, reason: str
) -> None:
    """Hand the conversation to a person: the assistant stays silent until staff releases it."""
    conversation.status = ConversationStatus.ESCALATED
    conversation.ai_enabled = False
    await alert_staff(session, gateway, conversation, reason)
