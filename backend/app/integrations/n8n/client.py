"""Outbound triggers: signed POST to an n8n webhook."""

import hashlib
import hmac
import json

import httpx

from app.core.config import get_settings


def sign(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


async def trigger_workflow(path: str, payload: dict) -> None:
    s = get_settings()
    if not (s.n8n_base_url and s.n8n_webhook_secret):
        raise RuntimeError("n8n is not configured")
    body = json.dumps(payload, ensure_ascii=False, default=str).encode()
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.post(
            f"{s.n8n_base_url.rstrip('/')}/webhook/{path.lstrip('/')}",
            content=body,
            headers={
                "Content-Type": "application/json",
                "X-EstatePilot-Signature": sign(body, s.n8n_webhook_secret.get_secret_value()),
            },
        )
        response.raise_for_status()
