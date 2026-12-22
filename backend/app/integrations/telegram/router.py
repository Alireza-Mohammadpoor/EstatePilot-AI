import hmac
import logging

from aiogram.types import Update
from fastapi import APIRouter, Header, HTTPException, Request

from app.core.config import get_settings

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/webhook")
async def webhook(request: Request, x_telegram_bot_api_secret_token: str | None = Header(default=None)):
    settings = get_settings()
    gateway = request.app.state.telegram
    if gateway.bot is None or settings.telegram_webhook_secret is None:
        raise HTTPException(503, "Telegram webhook is not configured")
    expected = settings.telegram_webhook_secret.get_secret_value()
    if not hmac.compare_digest((x_telegram_bot_api_secret_token or "").encode(), expected.encode()):
        raise HTTPException(403, "Invalid secret token")
    update = Update.model_validate(await request.json(), context={"bot": gateway.bot})
    try:
        await request.app.state.dispatcher.feed_update(gateway.bot, update)
    except Exception:
        # Non-2xx makes Telegram retry; database errors are worth retrying.
        logger.exception("Failed to process Telegram update %s", update.update_id)
        raise HTTPException(500, "Processing failed") from None
    return {"ok": True}
