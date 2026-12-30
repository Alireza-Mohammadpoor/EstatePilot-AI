"""Assistant replies: re-checks that AI may still speak, sends, and records each message."""

import asyncio
import logging
import uuid
from dataclasses import dataclass

from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.types import FSInputFile, InlineKeyboardMarkup, ReplyKeyboardMarkup, ReplyKeyboardRemove
from sqlalchemy import func, select

from app.core.enums import ContentType, MediaKind, MessageDirection, SenderType
from app.db.session import get_session_factory
from app.integrations.storage.local import LocalStorage
from app.integrations.telegram.gateway import TelegramGateway, TelegramUnreachable
from app.modules.assistant import presenter
from app.modules.clients.models import Client
from app.modules.conversations.models import Conversation
from app.modules.messages.models import Message
from app.modules.properties.models import Property, PropertyFeature, PropertyMedia

logger = logging.getLogger(__name__)


@dataclass
class Reply:
    text: str = ""  # already HTML-escaped
    markup: InlineKeyboardMarkup | ReplyKeyboardMarkup | ReplyKeyboardRemove | None = None
    property_id: uuid.UUID | None = None


async def with_retry(send):
    """Retry once when Telegram asks us to slow down briefly."""
    try:
        return await send()
    except TelegramUnreachable as exc:
        cause = exc.__cause__
        if isinstance(cause, TelegramRetryAfter) and cause.retry_after <= 10:
            await asyncio.sleep(cause.retry_after)
            return await send()
        raise


def _local_file(storage_key: str) -> FSInputFile | None:
    try:
        path = LocalStorage().path(storage_key)
    except ValueError:
        return None
    return FSInputFile(path) if path.is_file() else None


async def _send_property(session, gateway: TelegramGateway, chat_id: int, property_id):
    """Returns (message_id, text, content_type), or None if the listing no longer exists."""
    prop = await session.get(Property, property_id)
    if prop is None:
        return None
    features = list(await session.execute(
        select(PropertyFeature.key, PropertyFeature.value).where(PropertyFeature.property_id == prop.id)
    ))
    cover = await session.scalar(
        select(PropertyMedia)
        .where(PropertyMedia.property_id == prop.id, PropertyMedia.kind == MediaKind.IMAGE)
        .order_by(PropertyMedia.is_cover.desc(), PropertyMedia.sort_order)
        .limit(1)
    )
    if cover is not None:
        caption = presenter.card(prop, features, 1000)
        # The cached file_id first; it stops working if the bot changes, so fall back to the file.
        for photo in (cover.telegram_file_id, _local_file(cover.storage_key)):
            if photo is None:
                continue
            try:
                message_id, file_id = await with_retry(lambda p=photo: gateway.send_photo(chat_id, p, caption))
            except TelegramUnreachable as exc:
                if isinstance(exc.__cause__, TelegramForbiddenError):
                    raise
                logger.warning("Photo for property %s was rejected", prop.id)
                continue
            cover.telegram_file_id = file_id
            return message_id, caption, ContentType.PHOTO
    text = presenter.card(prop, features, 3500)
    return await with_retry(lambda: gateway.send_text(chat_id, text)), text, ContentType.TEXT


async def send_replies(gateway: TelegramGateway, conversation_id, chat_id: int, replies: list[Reply]) -> bool:
    """Send in order. Stops (False) on the first failure or as soon as staff has taken over."""
    for reply in replies:
        async with get_session_factory()() as session:
            if not await session.scalar(select(Conversation.ai_enabled).where(Conversation.id == conversation_id)):
                return False
            try:
                if reply.property_id:
                    sent = await _send_property(session, gateway, chat_id, reply.property_id)
                    if sent is None:
                        continue
                    message_id, text, content_type = sent
                else:
                    text, content_type = reply.text, ContentType.TEXT
                    message_id = await with_retry(lambda r=reply: gateway.send_text(chat_id, r.text, r.markup))
            except TelegramUnreachable as exc:
                logger.warning("Could not deliver a reply for conversation %s: %s", conversation_id, exc)
                if isinstance(exc.__cause__, TelegramForbiddenError):
                    client = await session.scalar(select(Client).where(Client.telegram_chat_id == chat_id))
                    if client:
                        client.telegram_blocked_at = func.now()
                        await session.commit()
                return False
            session.add(Message(
                conversation_id=conversation_id, direction=MessageDirection.OUTBOUND, sender_type=SenderType.AI,
                content_type=content_type, content=text, external_message_id=message_id,
            ))
            await session.commit()
    return True
