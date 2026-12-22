import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Index, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ConversationChannel, ConversationStatus, enum_type
from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Conversation(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "conversations"

    channel: Mapped[ConversationChannel] = mapped_column(
        enum_type(ConversationChannel), default=ConversationChannel.TELEGRAM
    )
    external_chat_id: Mapped[int] = mapped_column(BigInteger)
    client_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("clients.id", ondelete="SET NULL"), index=True)
    assigned_user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
    status: Mapped[ConversationStatus] = mapped_column(
        enum_type(ConversationStatus), default=ConversationStatus.OPEN, server_default="open"
    )
    ai_enabled: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("channel", "external_chat_id", name="uq_conversations_channel_chat"),
        Index("ix_conversations_status_last", "status", "last_message_at"),
    )
