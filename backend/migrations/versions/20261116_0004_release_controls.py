"""Persist sessions, preferences, reading history and AI spending."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = '0004'
down_revision = '0003'
branch_labels = depends_on = None


def upgrade():
    op.add_column('users', sa.Column('auth_version', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('users', sa.Column('user_interests', pg.ARRAY(sa.String()), nullable=False, server_default='{}'))
    for name in ('notification_preferences', 'source_preferences'):
        op.add_column('users', sa.Column(name, pg.JSONB(), nullable=False, server_default='{}'))
    op.add_column('user_saved_reports', sa.Column('folder', sa.String(100), nullable=False, server_default='default'))
    op.create_table('auth_sessions',
        sa.Column('id', pg.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', pg.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('purpose', sa.String(20), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('consumed_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()))
    op.create_table('report_reads',
        sa.Column('id', pg.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', pg.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('report_id', pg.UUID(as_uuid=True), sa.ForeignKey('reports.id', ondelete='CASCADE'), nullable=False),
        sa.Column('period', sa.String(7), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint('user_id', 'report_id', 'period', name='uq_report_read_period'))
    op.create_table('ai_spend',
        sa.Column('id', pg.UUID(as_uuid=True), primary_key=True),
        sa.Column('model', sa.String(255), nullable=False),
        sa.Column('reserved_usd', sa.Numeric(14, 6), nullable=False),
        sa.Column('charged_usd', sa.Numeric(14, 6)),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('input_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('output_tokens', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), index=True))


def downgrade():
    for table in ('ai_spend', 'report_reads', 'auth_sessions'):
        op.drop_table(table)
    op.drop_column('user_saved_reports', 'folder')
    for name in ('source_preferences', 'notification_preferences', 'user_interests', 'auth_version'):
        op.drop_column('users', name)
