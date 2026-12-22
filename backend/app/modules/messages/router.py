import uuid

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import SessionDep, require_permission
from app.core.enums import ContentType, MessageDirection, SenderType
from app.core.schemas import ReadModel
from app.integrations.telegram.gateway import TelegramNotConfigured, TelegramUnreachable
from app.integrations.telegram.service import send_to_conversation
from app.modules.conversations.router import get_visible
from app.modules.messages.models import Message
from app.modules.users.models import User

router = APIRouter()


class MessageRead(ReadModel):
    direction: MessageDirection
    sender_type: SenderType
    content_type: ContentType
    content: str | None


class MessageSend(BaseModel):
    text: str = Field(min_length=1, max_length=4096)  # Telegram text limit


@router.get("/{conversation_id}/messages", response_model=list[MessageRead])
async def list_messages(
    conversation_id: uuid.UUID, session: SessionDep,
    user: User = Depends(require_permission("conversations:read")),
):
    await get_visible(session, conversation_id, user)
    rows = await session.scalars(
        select(Message).where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc()).limit(100)
    )
    return list(rows)[::-1]


@router.post("/{conversation_id}/messages", response_model=MessageRead, status_code=201)
async def send_message(
    conversation_id: uuid.UUID, payload: MessageSend, request: Request, session: SessionDep,
    user: User = Depends(require_permission("conversations:write")),
):
    conversation = await get_visible(session, conversation_id, user)
    try:
        return await send_to_conversation(
            session, request.app.state.telegram, conversation, payload.text,
            sender_type=SenderType.EMPLOYEE, sender_user_id=user.id,
        )
    except TelegramNotConfigured as exc:
        raise HTTPException(503, "Telegram is not configured") from exc
    except TelegramUnreachable as exc:
        raise HTTPException(409, str(exc)) from exc
