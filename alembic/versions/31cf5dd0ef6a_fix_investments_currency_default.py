"""fix investments currency server default to match app base currency

Revision ID: 31cf5dd0ef6a
Revises: c3d4e5f6a7b8
Create Date: 2026-08-25 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '31cf5dd0ef6a'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('investments') as batch_op:
        batch_op.alter_column(
            'currency',
            existing_type=sa.String(length=3),
            server_default='PHP',
            existing_nullable=True,
        )


def downgrade() -> None:
    with op.batch_alter_table('investments') as batch_op:
        batch_op.alter_column(
            'currency',
            existing_type=sa.String(length=3),
            server_default='USD',
            existing_nullable=True,
        )
