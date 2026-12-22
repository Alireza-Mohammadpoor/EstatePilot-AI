"""Local development without a public URL. Do not run together with a configured webhook."""

import asyncio
import logging

from app.db import registry  # noqa: F401
from app.integrations.telegram.gateway import TelegramGateway
from app.integrations.telegram.handlers import build_dispatcher


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    gateway = TelegramGateway.from_settings()
    if gateway.bot is None:
        raise SystemExit("Set TELEGRAM_BOT_TOKEN first")
    await gateway.bot.delete_webhook()
    await build_dispatcher().start_polling(gateway.bot)


if __name__ == "__main__":
    asyncio.run(main())
