import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin, TimestampMixin, UUIDPKMixin


class TelegramUpdate(Base):
    """One row per Telegram update, so a redelivered update is not processed twice."""

    __tablename__ = "telegram_updates"

    update_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    status: Mapped[str] = mapped_column(String(16))  # processing | done
    claimed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PropertySearch(UUIDPKMixin, TimestampMixin, Base):
    """What one conversation is looking for, and which results it has seen."""

    __tablename__ = "property_searches"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), unique=True
    )
    criteria: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    asked: Mapped[list[str]] = mapped_column(JSONB, default=list)  # questions already asked
    shown_ids: Mapped[list[str]] = mapped_column(JSONB, default=list)  # listings already delivered
    version: Mapped[int] = mapped_column(Integer, default=0)  # invalidates old "show more" buttons
    # Messages up to this time belong to a cancelled search and are not sent to the LLM.
    history_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StaffMessage(UUIDPKMixin, CreatedAtMixin, Base):
    """A Telegram message sent to staff about a conversation. Replying to it reaches that customer."""

    __tablename__ = "staff_messages"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), index=True
    )
    chat_id: Mapped[int] = mapped_column(BigInteger)
    message_id: Mapped[int] = mapped_column(BigInteger)

    __table_args__ = (UniqueConstraint("chat_id", "message_id", name="uq_staff_messages_chat_message"),)
