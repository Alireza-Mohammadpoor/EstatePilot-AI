"""aiogram handlers (private chats only). Staff are recognised by numeric Telegram id, nothing else."""

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, Message

from app.core.enums import ContentType
from app.integrations.telegram.dedupe import process_once
from app.integrations.telegram.gateway import TelegramGateway
from app.integrations.telegram.inbound import IncomingMessage
from app.modules.assistant import presenter, service, staff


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


async def on_start(message: Message, bot: Bot) -> None:
    await service.handle_customer(bot, _incoming(message), "start")


async def on_help(message: Message, bot: Bot) -> None:
    await service.handle_customer(bot, _incoming(message), "help")


async def on_cancel(message: Message, bot: Bot) -> None:
    await service.handle_customer(bot, _incoming(message), "cancel")


async def on_message(message: Message, bot: Bot) -> None:
    await service.handle_customer(bot, _incoming(message))


async def on_show_more(callback: CallbackQuery, bot: Bot) -> None:
    if callback.message is None:
        await callback.answer(presenter.STALE_BUTTON, show_alert=True)
        return
    alert = await service.show_more(
        bot, chat_id=callback.message.chat.id, user_id=callback.from_user.id, data=callback.data or ""
    )
    await callback.answer(alert, show_alert=bool(alert))


async def on_id(message: Message) -> None:
    """Lets the office manager find the number to put in MANAGER_TELEGRAM_ID."""
    await message.answer(f"Telegram ID: {message.from_user.id}")


async def on_staff_message(message: Message, bot: Bot) -> None:
    replies = await staff.handle(
        TelegramGateway(bot), telegram_id=message.from_user.id, text=message.text,
        reply_to_id=message.reply_to_message.message_id if message.reply_to_message else None,
    )
    for text in replies:
        await message.answer(text, parse_mode=None)


async def _is_staff(message: Message) -> bool:
    return message.from_user is not None and await staff.is_staff(message.from_user.id)


def build_dispatcher() -> Dispatcher:
    common = Router(name="common")
    common.message.filter(F.chat.type == ChatType.PRIVATE)
    common.message.register(on_id, Command("id"))

    staff_router = Router(name="staff")
    staff_router.message.filter(F.chat.type == ChatType.PRIVATE, _is_staff)
    staff_router.message.register(on_staff_message)

    clients = Router(name="clients")
    clients.message.filter(F.chat.type == ChatType.PRIVATE)
    clients.message.register(on_start, CommandStart())
    clients.message.register(on_help, Command("help"))
    clients.message.register(on_cancel, Command("cancel"))
    clients.message.register(on_message)
    clients.callback_query.register(on_show_more, F.data.startswith("more:"))

    dispatcher = Dispatcher()
    dispatcher.update.outer_middleware(process_once)
    dispatcher.include_routers(common, staff_router, clients)
    return dispatcher
