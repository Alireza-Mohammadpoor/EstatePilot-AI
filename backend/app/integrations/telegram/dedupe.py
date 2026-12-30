"""Process each Telegram update once, and never leak internals when processing fails."""

import logging
from datetime import timedelta

from aiogram import Bot
from aiogram.types import Update
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert

from app.db.session import get_session_factory
from app.modules.assistant.models import TelegramUpdate
from app.modules.assistant.presenter import FAILURE
from app.modules.conversations.models import Conversation

logger = logging.getLogger(__name__)
STALE_AFTER = timedelta(minutes=5)  # a claim this old belongs to a process that died


async def _claim(update_id: int) -> bool:
    async with get_session_factory()() as session:
        claimed = await session.scalar(
            insert(TelegramUpdate).values(update_id=update_id, status="processing")
            .on_conflict_do_nothing().returning(TelegramUpdate.update_id)
        )
        if claimed is None:
            claimed = await session.scalar(
                update(TelegramUpdate)
                .where(
                    TelegramUpdate.update_id == update_id, TelegramUpdate.status == "processing",
                    TelegramUpdate.claimed_at < func.now() - STALE_AFTER,
                )
                .values(claimed_at=func.now()).returning(TelegramUpdate.update_id)
            )
        await session.commit()
        return claimed is not None


async def _finish(update_id: int, *, succeeded: bool) -> None:
    async with get_session_factory()() as session:
        where = TelegramUpdate.update_id == update_id
        await session.execute(
            update(TelegramUpdate).where(where).values(status="done") if succeeded
            else delete(TelegramUpdate).where(where)  # released, so a redelivery is retried
        )
        await session.commit()


async def _may_reply(chat_id: int) -> bool:
    """Stay silent in a conversation that staff has taken over."""
    try:
        async with get_session_factory()() as session:
            enabled = await session.scalar(
                select(Conversation.ai_enabled).where(Conversation.external_chat_id == chat_id)
            )
        return enabled is not False
    except Exception:  # the database is down: a generic apology is still safe
        return True


async def process_once(handler, event: Update, data: dict):
    bot: Bot = data["bot"]
    try:
        if not await _claim(event.update_id):
            return None
        try:
            result = await handler(event, data)
        except Exception:
            await _finish(event.update_id, succeeded=False)
            raise
        await _finish(event.update_id, succeeded=True)
        return result
    except Exception as exc:
        logger.error("Telegram update %s failed: %s", event.update_id, type(exc).__name__)
        message = event.message or (event.callback_query and event.callback_query.message)
        if message and message.chat.type == "private" and await _may_reply(message.chat.id):
            try:
                await bot.send_message(message.chat.id, FAILURE)
            except Exception:
                logger.warning("Could not report the failure to the chat")
        # Without the original exception: database errors carry customer text in their parameters.
        raise RuntimeError(f"Telegram update processing failed: {type(exc).__name__}") from None
