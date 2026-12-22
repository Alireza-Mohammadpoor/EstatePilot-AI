"""Endpoints n8n calls on a schedule, authenticated with a shared token."""

import hmac

from fastapi import APIRouter, Depends, Header, HTTPException, Request

from app.api.deps import SessionDep
from app.core.config import get_settings
from app.workflows.reminders import dispatch_due_reminders


def require_n8n_token(x_n8n_token: str | None = Header(default=None)) -> None:
    token = get_settings().n8n_inbound_token
    if token is None:
        raise HTTPException(503, "n8n integration is not configured")
    if not hmac.compare_digest((x_n8n_token or "").encode(), token.get_secret_value().encode()):
        raise HTTPException(401, "Invalid token")


router = APIRouter(dependencies=[Depends(require_n8n_token)])


@router.post("/reminders/dispatch")
async def dispatch_reminders(request: Request, session: SessionDep) -> dict[str, int]:
    return {"dispatched": await dispatch_due_reminders(session, request.app.state.telegram)}
