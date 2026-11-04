"""payment orders survive account deletion (user_id SET NULL)

Revision ID: 0005
Revises: 0004
"""
from typing import Sequence, Union

from alembic import op

revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column('payment_orders', 'user_id', nullable=True)
    op.drop_constraint('payment_orders_user_id_fkey', 'payment_orders', type_='foreignkey')
    op.create_foreign_key('payment_orders_user_id_fkey', 'payment_orders', 'users', ['user_id'], ['id'], ondelete='SET NULL')


def downgrade() -> None:
    op.drop_constraint('payment_orders_user_id_fkey', 'payment_orders', type_='foreignkey')
    op.create_foreign_key('payment_orders_user_id_fkey', 'payment_orders', 'users', ['user_id'], ['id'], ondelete='CASCADE')
    op.alter_column('payment_orders', 'user_id', nullable=False)
