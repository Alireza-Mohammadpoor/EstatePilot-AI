"""knowledge document visibility

Existing rows become 'internal', so nothing is exposed to customers until a person publishes it.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "knowledge_documents",
        sa.Column("visibility", sa.String(length=32), server_default="internal", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_knowledge_documents_visibility"),
        "knowledge_documents",
        "visibility IN ('internal', 'public')",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_knowledge_documents_visibility"), "knowledge_documents", type_="check")
    op.drop_column("knowledge_documents", "visibility")
