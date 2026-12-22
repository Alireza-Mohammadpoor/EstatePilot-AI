import asyncio

from app.core.config import get_settings
from app.integrations.telegram.gateway import TelegramGateway


async def main() -> None:
    s = get_settings()
    gateway = TelegramGateway.from_settings()
    if not (gateway.bot and s.telegram_webhook_url and s.telegram_webhook_secret):
        raise SystemExit("Set TELEGRAM_BOT_TOKEN, TELEGRAM_WEBHOOK_URL and TELEGRAM_WEBHOOK_SECRET")
    await gateway.bot.set_webhook(
        s.telegram_webhook_url, secret_token=s.telegram_webhook_secret.get_secret_value(),
        allowed_updates=["message"],
    )
    await gateway.close()
    print("Webhook set.")


if __name__ == "__main__":
    asyncio.run(main())
