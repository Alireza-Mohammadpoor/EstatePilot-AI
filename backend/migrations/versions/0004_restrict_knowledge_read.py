"""restrict knowledge read permission to managers and admins

Revision ID: 0004
Revises: 0003
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE roles
        SET permissions = array_remove(permissions, 'knowledge:read')
        WHERE name = 'agent'
          AND 'knowledge:read' = ANY(permissions)
        """
    )


def downgrade() -> None:
    op.execute(
        """
        UPDATE roles
        SET permissions = array_append(permissions, 'knowledge:read')
        WHERE name = 'agent'
          AND NOT ('knowledge:read' = ANY(permissions))
        """
    )
