"""referrals: who invited whom + how many 3-friend rewards were granted

Revision ID: 0006
Revises: 0005
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('users', sa.Column('referred_by', sa.Integer(), nullable=True))
    op.create_foreign_key('users_referred_by_fkey', 'users', 'users', ['referred_by'], ['id'], ondelete='SET NULL')
    op.create_index('ix_users_referred_by', 'users', ['referred_by'])
    op.add_column('users', sa.Column('referral_rewards', sa.Integer(), nullable=False, server_default='0'))


def downgrade() -> None:
    op.drop_column('users', 'referral_rewards')
    op.drop_index('ix_users_referred_by', 'users')
    op.drop_constraint('users_referred_by_fkey', 'users', type_='foreignkey')
    op.drop_column('users', 'referred_by')
