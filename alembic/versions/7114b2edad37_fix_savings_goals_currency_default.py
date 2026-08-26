"""fix savings_goals currency server default to match app base currency

Revision ID: 7114b2edad37
Revises: 31cf5dd0ef6a
Create Date: 2026-08-26 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7114b2edad37'
down_revision: Union[str, None] = '31cf5dd0ef6a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('savings_goals') as batch_op:
        batch_op.alter_column(
            'currency',
            existing_type=sa.String(length=3),
            server_default='PHP',
            existing_nullable=True,
        )


def downgrade() -> None:
    with op.batch_alter_table('savings_goals') as batch_op:
        batch_op.alter_column(
            'currency',
            existing_type=sa.String(length=3),
            server_default='USD',
            existing_nullable=True,
        )
