import uuid
from typing import Any

from sqlalchemy import BigInteger, ForeignKey, Index, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ContentType, MessageDirection, SenderType, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Message(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "messages"

    conversation_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"))
    direction: Mapped[MessageDirection] = mapped_column(enum_type(MessageDirection))
    sender_type: Mapped[SenderType] = mapped_column(enum_type(SenderType))
    sender_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    content_type: Mapped[ContentType] = mapped_column(enum_type(ContentType), default=ContentType.TEXT)
    content: Mapped[str | None] = mapped_column(Text)
    external_message_id: Mapped[int | None] = mapped_column(BigInteger)
    payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    __table_args__ = (
        UniqueConstraint("conversation_id", "external_message_id", name="uq_messages_conversation_external"),
        Index("ix_messages_conversation_created", "conversation_id", "created_at"),
    )
