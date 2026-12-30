"""The only place that calls the Telegram Bot API."""

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.types import FSInputFile

from app.core.config import get_settings


class TelegramNotConfigured(RuntimeError):
    pass


class TelegramUnreachable(RuntimeError):
    """The recipient never started the bot, blocked it, or Telegram rejected the request."""


class TelegramGateway:
    def __init__(self, bot: Bot | None):
        self.bot = bot

    @classmethod
    def from_settings(cls) -> "TelegramGateway":
        token = get_settings().telegram_bot_token
        if token is None:
            return cls(None)
        return cls(Bot(token.get_secret_value(), default=DefaultBotProperties(parse_mode=ParseMode.HTML)))

    def _require(self) -> Bot:
        if self.bot is None:
            raise TelegramNotConfigured("TELEGRAM_BOT_TOKEN is not set")
        return self.bot

    async def send_text(self, chat_id: int, html_text: str, reply_markup=None) -> int:
        bot = self._require()
        try:
            return (await bot.send_message(chat_id, html_text, reply_markup=reply_markup)).message_id
        except TelegramForbiddenError as exc:
            raise TelegramUnreachable("Recipient blocked the bot") from exc
        except TelegramAPIError as exc:
            raise TelegramUnreachable(f"Telegram rejected the message: {type(exc).__name__}") from exc

    async def send_photo(self, chat_id: int, photo: str | FSInputFile, caption: str) -> tuple[int, str]:
        """Returns (message_id, file_id). Captions are limited to 1024 characters."""
        bot = self._require()
        try:
            message = await bot.send_photo(chat_id, photo, caption=caption)
        except TelegramAPIError as exc:
            raise TelegramUnreachable(f"Telegram rejected the photo: {type(exc).__name__}") from exc
        return message.message_id, message.photo[-1].file_id

    async def close(self) -> None:
        if self.bot is not None:
            await self.bot.session.close()
