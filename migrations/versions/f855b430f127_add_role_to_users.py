"""add role to users

Revision ID: f855b430f127
Revises: 8e6795b51d02
Create Date: 2026-12-04 16:13:56.256939

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f855b430f127'
down_revision: Union[str, Sequence[str], None] = '8e6795b51d02'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('role', sa.String(20), nullable=False, server_default='user'))

def downgrade() -> None:
    op.drop_column('users', 'role')
