import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select

from app.api.crud import audit, paginate
from app.api.deps import SessionDep, require_permission
from app.core.enums import ConversationChannel, ConversationStatus
from app.core.schemas import Page, ReadModel
from app.modules.conversations.models import Conversation
from app.modules.users.models import User

router = APIRouter()


class ConversationRead(ReadModel):
    channel: ConversationChannel
    client_id: uuid.UUID | None
    assigned_user_id: uuid.UUID | None
    status: ConversationStatus
    ai_enabled: bool
    last_message_at: datetime | None


class AssignRequest(BaseModel):
    user_id: uuid.UUID


async def get_visible(session, conversation_id: uuid.UUID, user: User) -> Conversation:
    obj = await session.get(Conversation, conversation_id)
    if obj is None or not (
        user.has_permission("conversations:read_all") or obj.assigned_user_id == user.id
    ):
        raise HTTPException(404, "Not found")
    return obj


@router.get("", response_model=Page[ConversationRead])
async def list_conversations(
    session: SessionDep,
    user: User = Depends(require_permission("conversations:read")),
    status: ConversationStatus | None = None,
    limit: int = Query(25, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    q = select(Conversation)
    if not user.has_permission("conversations:read_all"):
        q = q.where(Conversation.assigned_user_id == user.id)
    if status:
        q = q.where(Conversation.status == status)
    return await paginate(session, q, Conversation.last_message_at, limit, offset)


@router.post("/{conversation_id}/assign", response_model=ConversationRead)
async def assign(
    conversation_id: uuid.UUID, payload: AssignRequest, session: SessionDep,
    user: User = Depends(require_permission("conversations:write")),
):
    """Hand a conversation to an employee; AI replies are switched off."""
    conversation = await get_visible(session, conversation_id, user)
    if await session.get(User, payload.user_id) is None:
        raise HTTPException(422, "Unknown user")
    conversation.assigned_user_id = payload.user_id
    conversation.status = ConversationStatus.ESCALATED
    conversation.ai_enabled = False
    audit(session, user, "update", conversation, {"assigned_user_id": str(payload.user_id)})
    await session.flush()
    await session.refresh(conversation)
    return conversation
