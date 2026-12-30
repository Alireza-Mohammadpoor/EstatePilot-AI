"""telegram property assistant

Only adds tables. No existing table or row is changed.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-24
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def _now(name):
    return sa.Column(name, sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False)


def _uuid_pk():
    return sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False)


def _conversation_fk(table):
    return sa.ForeignKeyConstraint(
        ["conversation_id"], ["conversations.id"], ondelete="CASCADE",
        name=op.f(f"fk_{table}_conversation_id_conversations"),
    )


def upgrade() -> None:
    op.create_table(
        "telegram_updates",
        sa.Column("update_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        _now("claimed_at"),
        sa.PrimaryKeyConstraint("update_id", name=op.f("pk_telegram_updates")),
    )
    op.create_table(
        "property_searches",
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("criteria", postgresql.JSONB(), nullable=False),
        sa.Column("asked", postgresql.JSONB(), nullable=False),
        sa.Column("shown_ids", postgresql.JSONB(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("history_from", sa.DateTime(timezone=True), nullable=True),
        _uuid_pk(),
        _now("created_at"),
        _now("updated_at"),
        _conversation_fk("property_searches"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_property_searches")),
        sa.UniqueConstraint("conversation_id", name=op.f("uq_property_searches_conversation_id")),
    )
    op.create_table(
        "staff_messages",
        sa.Column("conversation_id", sa.Uuid(), nullable=False),
        sa.Column("chat_id", sa.BigInteger(), nullable=False),
        sa.Column("message_id", sa.BigInteger(), nullable=False),
        _uuid_pk(),
        _now("created_at"),
        _conversation_fk("staff_messages"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_staff_messages")),
        sa.UniqueConstraint("chat_id", "message_id", name="uq_staff_messages_chat_message"),
    )
    op.create_index(op.f("ix_staff_messages_conversation_id"), "staff_messages", ["conversation_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_staff_messages_conversation_id"), table_name="staff_messages")
    op.drop_table("staff_messages")
    op.drop_table("property_searches")
    op.drop_table("telegram_updates")
