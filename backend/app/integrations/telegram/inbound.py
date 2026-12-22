"""Records incoming messages and links Telegram users to CRM clients."""

from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import (
    ActivityType,
    ContentType,
    ConversationChannel,
    ConversationStatus,
    LeadSource,
    MessageDirection,
    SenderType,
)
from app.modules.activities.models import Activity
from app.modules.clients.models import Client
from app.modules.conversations.models import Conversation
from app.modules.leads.models import Lead
from app.modules.messages.models import Message
from app.utils.phone import normalize_phone


@dataclass(frozen=True)
class IncomingMessage:
    chat_id: int
    user_id: int
    message_id: int
    full_name: str
    username: str | None
    text: str | None
    content_type: ContentType = ContentType.TEXT
    contact_phone: str | None = None  # only set when the user shared their OWN contact


@dataclass
class InboundResult:
    conversation: Conversation
    client: Client
    is_new_client: bool
    duplicate: bool = False


async def _resolve_client(session: AsyncSession, msg: IncomingMessage) -> tuple[Client, bool]:
    client = await session.scalar(select(Client).where(Client.telegram_user_id == msg.user_id))
    phone = None
    if msg.contact_phone:
        try:
            phone = normalize_phone(msg.contact_phone)
        except ValueError:
            phone = None
    match = await session.scalar(select(Client).where(Client.phone == phone)) if phone else None
    if client is None and match is not None and match.telegram_user_id is None:
        client = match
    if client is None:
        # If the number already belongs to another Telegram identity, leave it on that record.
        client = Client(
            full_name=msg.full_name or "Telegram user", source=LeadSource.TELEGRAM,
            phone=None if match else phone,
        )
        session.add(client)
        await session.flush()
        created = True
        if match:
            session.add(Activity(
                type=ActivityType.SYSTEM, client_id=client.id,
                subject="احتمال تکراری بودن مشتری", meta={"possible_duplicate_of": str(match.id)},
            ))
    else:
        created = False
        if phone and match is None and client.phone is None:
            client.phone = phone
        elif match is not None and match.id != client.id:
            # Two records for one person: never merge automatically; flag for an employee.
            session.add(Activity(
                type=ActivityType.SYSTEM, client_id=client.id,
                subject="احتمال تکراری بودن مشتری", meta={"possible_duplicate_of": str(match.id)},
            ))
    now = datetime.now(UTC)
    client.telegram_user_id = msg.user_id
    client.telegram_chat_id = msg.chat_id
    client.telegram_username = msg.username
    client.telegram_started_at = client.telegram_started_at or now
    client.telegram_blocked_at = None
    await session.flush()
    return client, created


async def record_incoming(session: AsyncSession, msg: IncomingMessage) -> InboundResult:
    client, created = await _resolve_client(session, msg)
    conversation = await session.scalar(select(Conversation).where(
        Conversation.channel == ConversationChannel.TELEGRAM, Conversation.external_chat_id == msg.chat_id
    ))
    if conversation is None:
        conversation = Conversation(
            channel=ConversationChannel.TELEGRAM, external_chat_id=msg.chat_id,
            client_id=client.id, assigned_user_id=client.assigned_agent_id,
        )
        session.add(conversation)
        await session.flush()
    elif await session.scalar(select(Message.id).where(
        Message.conversation_id == conversation.id, Message.external_message_id == msg.message_id
    )):
        return InboundResult(conversation, client, created, duplicate=True)  # webhook retry

    conversation.client_id = client.id
    conversation.last_message_at = datetime.now(UTC)
    if conversation.status == ConversationStatus.CLOSED:
        conversation.status = ConversationStatus.OPEN
    session.add(Message(
        conversation_id=conversation.id, direction=MessageDirection.INBOUND, sender_type=SenderType.CLIENT,
        content_type=msg.content_type, content=msg.text, external_message_id=msg.message_id,
    ))
    if created:
        session.add(Lead(client_id=client.id, source=LeadSource.TELEGRAM))
    return InboundResult(conversation, client, created)
