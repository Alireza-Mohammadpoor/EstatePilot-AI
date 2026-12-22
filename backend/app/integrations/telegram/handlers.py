"""aiogram handlers (private chats only)."""

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatType
from aiogram.filters import CommandStart
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup, ReplyKeyboardRemove

from app.core.enums import ContentType
from app.db.session import get_session_factory
from app.integrations.telegram.gateway import TelegramGateway
from app.integrations.telegram.inbound import IncomingMessage, record_incoming
from app.integrations.telegram.service import escalate


def _incoming(message: Message) -> IncomingMessage:
    user = message.from_user
    assert user is not None
    contact = message.contact
    kind = (
        ContentType.CONTACT if contact else ContentType.PHOTO if message.photo
        else ContentType.DOCUMENT if message.document else ContentType.LOCATION if message.location
        else ContentType.TEXT if message.text else ContentType.OTHER
    )
    return IncomingMessage(
        chat_id=message.chat.id, user_id=user.id, message_id=message.message_id,
        full_name=user.full_name, username=user.username, text=message.text or message.caption,
        content_type=kind,
        # Accept a phone number only if it is the sender's own contact card.
        contact_phone=contact.phone_number if contact and contact.user_id == user.id else None,
    )


async def _store(message: Message, bot: Bot) -> None:
    async with get_session_factory()() as session:
        result = await record_incoming(session, _incoming(message))
        if not result.duplicate and not message.contact:
            # AI auto-reply is not wired yet, so every conversation that needs an answer goes to staff.
            await escalate(session, TelegramGateway(bot), result.conversation, "پیام جدید در تلگرام")
        await session.commit()


async def on_start(message: Message, bot: Bot) -> None:
    await _store(message, bot)
    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="ارسال شماره تماس", request_contact=True)]],
        resize_keyboard=True, one_time_keyboard=True,
    )
    await message.answer(
        "سلام! به مشاور املاک خوش آمدید. برای پیگیری بهتر می‌توانید شماره تماس خود را ارسال کنید.",
        reply_markup=keyboard,
    )


async def on_contact(message: Message, bot: Bot) -> None:
    await _store(message, bot)
    await message.answer("شماره شما ثبت شد. همکاران ما پیگیری می‌کنند.", reply_markup=ReplyKeyboardRemove())


async def on_message(message: Message, bot: Bot) -> None:
    await _store(message, bot)
    await message.answer("پیام شما دریافت شد. همکاران ما به‌زودی پاسخ می‌دهند.")


def build_dispatcher() -> Dispatcher:
    router = Router(name="clients")
    router.message.filter(F.chat.type == ChatType.PRIVATE)
    router.message.register(on_start, CommandStart())
    router.message.register(on_contact, F.contact)
    router.message.register(on_message)
    dispatcher = Dispatcher()
    dispatcher.include_router(router)
    return dispatcher
