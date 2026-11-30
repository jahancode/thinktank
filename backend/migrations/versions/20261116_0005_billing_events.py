"""Deduplicate signed billing webhook events."""
from alembic import op
import sqlalchemy as sa
revision='0005'
down_revision='0004'
branch_labels=depends_on=None
def upgrade():
    op.create_table('billing_events',sa.Column('id',sa.String(255),primary_key=True),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
def downgrade():
    op.drop_table('billing_events')
