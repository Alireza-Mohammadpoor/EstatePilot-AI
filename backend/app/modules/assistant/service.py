"""One customer message in, validated state changes, database-backed replies out.

No database transaction is held while the LLM is called, and AI permission is re-checked afterwards.
"""

import asyncio
import html
import logging
import re
import weakref
from datetime import UTC, datetime

from agentcore.errors import ProviderNotConfigured
from aiogram import Bot
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import ContentType, ConversationChannel, ConversationStatus, MessageDirection
from app.db.session import get_session_factory
from app.integrations.llm.factory import get_llm_provider
from app.integrations.telegram.gateway import TelegramGateway
from app.integrations.telegram.inbound import IncomingMessage, record_incoming
from app.integrations.telegram.service import alert_staff, escalate
from app.modules.ai.models import PendingQuestion
from app.modules.assistant import crm, presenter
from app.modules.assistant.criteria import Extraction, apply, guard_transaction, next_question
from app.modules.assistant.delivery import Reply, send_replies
from app.modules.assistant.extraction import extract
from app.modules.assistant.models import PropertySearch
from app.modules.assistant.search import find_by_code, search, vocabulary
from app.modules.clients.models import Client
from app.modules.conversations.models import Conversation
from app.modules.messages.models import Message

logger = logging.getLogger(__name__)

MAX_MESSAGE_CHARS = 1500
HISTORY_SIZE = 6
_PHONE = re.compile(r"(?:\+98|0098|0)9\d{9}|(?:\+۹۸|۰)۹[۰-۹]{9}")
_TAG = re.compile(r"</?(?:b|i|u|code|pre|a)\b[^>]*>")
_locks: weakref.WeakValueDictionary[int, asyncio.Lock] = weakref.WeakValueDictionary()
HINT = "اگر می‌خواهید چیزی را تغییر دهید بنویسید؛ سؤال دیگری هم دارید بپرسید."


def _lock(chat_id: int) -> asyncio.Lock:
    """Serialises one customer's messages within this process."""
    lock = _locks.get(chat_id)
    if lock is None:
        _locks[chat_id] = lock = asyncio.Lock()
    return lock


async def _state(session: AsyncSession, conversation_id) -> PropertySearch:
    row = await session.scalar(
        select(PropertySearch).where(PropertySearch.conversation_id == conversation_id).with_for_update()
    )
    if row is None:
        row = PropertySearch(conversation_id=conversation_id, criteria={}, asked=[], shown_ids=[], version=0)
        session.add(row)
        await session.flush()
    return row


def _reset(state: PropertySearch) -> None:
    state.criteria, state.asked, state.shown_ids = {}, [], []
    state.version += 1
    state.history_from = datetime.now(UTC)


def _plain(content: str) -> str:
    """Stored replies are HTML; drop the markup and any phone number before the LLM sees it."""
    return _PHONE.sub("[شماره]", html.unescape(_TAG.sub("", content)))


async def _history(session: AsyncSession, state: PropertySearch, exclude_message_id: int) -> list[dict]:
    query = select(Message).where(
        Message.conversation_id == state.conversation_id,
        Message.external_message_id != exclude_message_id,
        Message.content.is_not(None),
    )
    if state.history_from is not None:
        query = query.where(Message.created_at > state.history_from)
    rows = await session.scalars(
        query.order_by(Message.created_at.desc(), Message.external_message_id.desc()).limit(HISTORY_SIZE)
    )
    return [
        {
            "from": "customer" if m.direction == MessageDirection.INBOUND else "bot",
            "text": _plain(m.content)[:300],
        }
        for m in list(rows)[::-1]
    ]


def _who(client: Client) -> str:
    return client.full_name + (f" (@{client.telegram_username})" if client.telegram_username else "")


async def _alert(gateway: TelegramGateway, conversation_id, client: Client, reason: str, text: str = "") -> None:
    async with get_session_factory()() as session:
        conversation = await session.get(Conversation, conversation_id)
        body = f"{reason}\nمشتری: {_who(client)}" + (f"\nپیام: {text[:2000]}" if text else "")
        await alert_staff(session, gateway, conversation, body)
        await session.commit()


async def _handoff(
    gateway: TelegramGateway, conversation_id, client: Client, question: str, history: list[dict]
) -> None:
    """Record the question for staff and stop the assistant until they release the conversation."""
    async with get_session_factory()() as session:
        conversation = await session.get(Conversation, conversation_id, with_for_update=True)
        if not conversation.ai_enabled:
            return
        state = await _state(session, conversation_id)
        criteria = html.unescape(presenter.summary(state.criteria)) if "transaction" in state.criteria else ""
        session.add(PendingQuestion(
            question=question, conversation_id=conversation_id,
            context={"customer": _who(client), "criteria": criteria, "history": history[-4:]},
        ))
        lines = [f"مشتری: {_who(client)}"]
        if criteria:
            lines.append(f"در جست‌وجوی: {criteria}")
        lines += [f"{'مشتری' if h['from'] == 'customer' else 'ربات'}: {h['text'][:150]}" for h in history[-4:]]
        lines.append(f"سؤال: {question[:1500]}")
        await escalate(session, gateway, conversation, "\n".join(lines))
        await session.commit()


async def _page(session: AsyncSession, state: PropertySearch) -> tuple[list[Reply], list[str], int]:
    """Replies for the next unseen matches, their ids, and the total number of unseen matches."""
    ids, total = await search(session, state.criteria, exclude=state.shown_ids, limit=presenter.PAGE_SIZE)
    replies = [Reply(property_id=i) for i in ids]
    if remaining := total - len(ids):
        offset = len(state.shown_ids) + len(ids)
        button = InlineKeyboardButton(text="نمایش موارد بیشتر", callback_data=f"more:{state.version}:{offset}")
        replies.append(Reply(
            f"{presenter.fa(remaining)} مورد دیگر هم هست.", InlineKeyboardMarkup(inline_keyboard=[[button]])
        ))
    return replies, [str(i) for i in ids], total


async def _decide(session: AsyncSession, state: PropertySearch, reading: Extraction) -> tuple[list[Reply], list[str]]:
    """Turn a confident reading into replies. Returns (replies, ids to mark shown once delivered)."""
    if reading.reset:
        _reset(state)
    replies: list[Reply] = []
    other_request = reading.needs_manager or reading.property_code or reading.show_more
    if reading.property_code:
        if prop := await find_by_code(session, reading.property_code):
            replies.append(Reply(property_id=prop.id))
        elif not reading.needs_manager:
            replies.append(Reply(presenter.CODE_NOT_FOUND))

    criteria, ambiguous = apply(state.criteria, reading.model_copy(update={"reset": False}))
    # "Either is fine" must not keep an old choice or become a search across sale and rental.
    if "transaction" in reading.no_preference:
        criteria.pop("transaction", None)
    changed = criteria != state.criteria
    asked = list(dict.fromkeys([*state.asked, *reading.no_preference]))
    if changed:  # new criteria start a new result set
        state.shown_ids = []
        state.version += 1
    state.criteria, state.asked = criteria, asked
    if reading.needs_manager:
        return replies, []
    if ambiguous:
        return [*replies, Reply(presenter.AMBIGUOUS_AMOUNT)], []
    if reading.show_more and not changed and "searched" in asked and "transaction" in criteria:
        page, ids, _ = await _page(session, state)
        return [*replies, *(page or [Reply(presenter.NO_MORE)])], ids
    if not (changed or reading.show_results or not other_request):
        return replies, []

    searched = "searched" in asked
    if searched and not (changed or reading.show_results or reading.no_preference):
        return [*replies, Reply(HINT)], []
    field = next_question(criteria, asked)
    if "transaction" in criteria and (searched or reading.show_results):
        field = None
    if field:
        state.asked = [*asked, field]
        return [*replies, Reply(html.escape(presenter.question_text(field, criteria, reading.answer, reading.ask)))], []

    state.shown_ids = []
    state.version += 1
    state.asked = list(dict.fromkeys([*asked, "searched"]))
    head = f"جست‌وجو: {presenter.summary(criteria)}"
    page, ids, total = await _page(session, state)
    if not total:
        return [*replies, Reply(f"{head}\n\n{presenter.NO_RESULTS}")], []
    return [*replies, Reply(f"{head}\n{presenter.fa(total)} ملک موجود پیدا شد:"), *page], ids


async def _mark_shown(conversation_id, version: int, ids: list[str]) -> None:
    async with get_session_factory()() as session:
        state = await _state(session, conversation_id)
        if state.version == version:
            state.shown_ids = [*state.shown_ids, *ids]
            await session.commit()


def _welcome() -> Reply:
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=presenter.CONTACT_BUTTON, request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True,
    )
    return Reply(f"{presenter.WELCOME}\n\nبرای پیگیری بهتر می‌توانید شماره تماس خود را هم ارسال کنید.", keyboard)


async def handle_customer(bot: Bot, incoming: IncomingMessage, command: str | None = None) -> None:
    async with _lock(incoming.chat_id):
        await _handle_customer(bot, incoming, command)


async def _handle_customer(bot: Bot, incoming: IncomingMessage, command: str | None) -> None:
    gateway = TelegramGateway(bot)
    chat_id, text = incoming.chat_id, (incoming.text or "").strip()
    fixed: Reply | None = None
    staff_reason: str | None = None

    async with get_session_factory()() as session:
        record = await record_incoming(session, incoming)
        conversation, client = record.conversation, record.client
        conversation_id = conversation.id
        state = await _state(session, conversation_id)
        if not conversation.ai_enabled:  # staff owns this conversation: nothing automatic, not even /start
            await alert_staff(
                session, gateway, conversation, f"مشتری: {_who(client)}\nپیام: {text or '[پیام غیرمتنی]'}",
                title="پیام جدید مشتری",
            )
            await session.commit()
            return
        if command in ("start", "cancel"):
            _reset(state)
            conversation.status = ConversationStatus.OPEN
            await crm.sync(session, client, {})
            fixed = _welcome() if command == "start" else Reply(presenter.CANCELLED)
        elif command == "help":
            fixed = Reply(presenter.HELP)
        elif incoming.content_type == ContentType.CONTACT:
            own = incoming.contact_phone is not None
            fixed = Reply(presenter.CONTACT_SAVED if own else presenter.CONTACT_NOT_OWN, ReplyKeyboardRemove())
        elif incoming.content_type != ContentType.TEXT or not text:
            fixed, staff_reason = Reply(presenter.TEXT_ONLY), "پیام غیرمتنی در تلگرام"
        else:
            conversation.status = ConversationStatus.AI_HANDLING
            history = await _history(session, state, incoming.message_id)
            context = {
                "saved_criteria": state.criteria,
                "still_missing": [next_question(state.criteria, state.asked)],
                "history": history,
                **await vocabulary(session),
            }
        await session.commit()

    if fixed is not None:
        if staff_reason:
            await _alert(gateway, conversation_id, client, staff_reason, text)
        await send_replies(gateway, conversation_id, chat_id, [fixed])
        return

    try:
        await bot.send_chat_action(chat_id, "typing")
    except Exception:  # cosmetic only
        pass
    safe_text = _PHONE.sub("[شماره]", text[:MAX_MESSAGE_CHARS])
    try:
        reading, confident = await extract(get_llm_provider(), safe_text, context)
    except ProviderNotConfigured as exc:
        logger.error("AI is not configured: %s. Set LLM_PROVIDER, LLM_BASE_URL, LLM_API_KEY and LLM_MODEL.", exc)
        await _alert(gateway, conversation_id, client, "هوش مصنوعی تنظیم نشده است", text)
        await send_replies(gateway, conversation_id, chat_id, [Reply(presenter.RECEIVED)])
        return
    except Exception as exc:  # timeouts, provider errors and malformed provider payloads
        logger.warning("LLM request failed for conversation %s: %s", conversation_id, type(exc).__name__)
        await _alert(gateway, conversation_id, client, "دستیار نتوانست پیام را بررسی کند", text)
        await send_replies(gateway, conversation_id, chat_id, [Reply(presenter.TRY_LATER)])
        return

    if reading is None or not (confident or reading.needs_manager):
        previous = next((h["text"] for h in reversed(history) if h["from"] == "bot"), "")
        if previous != presenter.NOT_UNDERSTOOD:
            await send_replies(gateway, conversation_id, chat_id, [Reply(presenter.NOT_UNDERSTOOD)])
        elif await send_replies(gateway, conversation_id, chat_id, [Reply(presenter.HANDOFF)]):
            await _handoff(gateway, conversation_id, client, text[:3000], history)  # second miss in a row
        return

    reading = guard_transaction(safe_text, reading)
    async with get_session_factory()() as session:
        conversation = await session.get(Conversation, conversation_id, with_for_update=True)
        if not conversation.ai_enabled:  # staff took over while the model was working
            return
        state = await _state(session, conversation_id)
        client = await session.get(Client, client.id)
        replies, ids = await _decide(session, state, reading) if confident else ([], [])
        if "سلام" in text and replies and not any(h["from"] == "bot" for h in history):
            replies.insert(0, Reply(presenter.GREETING))
        await crm.sync(session, client, state.criteria)
        version = state.version
        await session.commit()

    if reading.needs_manager:
        replies.append(Reply(presenter.HANDOFF))
    if await send_replies(gateway, conversation_id, chat_id, replies) and ids:
        await _mark_shown(conversation_id, version, ids)
    if reading.needs_manager:
        await _handoff(gateway, conversation_id, client, text[:3000], history)


async def show_more(bot: Bot, *, chat_id: int, user_id: int, data: str) -> str | None:
    """Handle the button. Returns an alert for the customer if the button can no longer be used."""
    try:
        _, version, offset = data.split(":")
        version, offset = int(version), int(offset)
    except ValueError:
        return presenter.STALE_BUTTON
    if chat_id != user_id:  # private chats only: a customer pages through their own results only
        return presenter.STALE_BUTTON
    async with _lock(chat_id):
        async with get_session_factory()() as session:
            conversation = await session.scalar(select(Conversation).where(
                Conversation.channel == ConversationChannel.TELEGRAM, Conversation.external_chat_id == chat_id
            ))
            if conversation is None or not conversation.ai_enabled:
                return presenter.STALE_BUTTON
            state = await _state(session, conversation.id)
            if state.version != version or len(state.shown_ids) != offset or "transaction" not in state.criteria:
                return presenter.STALE_BUTTON
            replies, ids, _ = await _page(session, state)
            # A listing sold since the last page simply does not come back.
            replies = replies or [Reply(presenter.NO_MORE)]
            conversation_id = conversation.id
            await session.commit()
        if await send_replies(TelegramGateway(bot), conversation_id, chat_id, replies) and ids:
            await _mark_shown(conversation_id, version, ids)
    return None
