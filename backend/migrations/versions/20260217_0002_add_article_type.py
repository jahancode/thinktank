"""Add article_type column to reports.

Revision ID: 0002
Revises: 0001
Create Date: 2026-02-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add article_type column with default 'article'
    op.add_column(
        'reports',
        sa.Column('article_type', sa.String(50), nullable=False, server_default='article'),
    )
    op.create_index('ix_reports_article_type', 'reports', ['article_type'])

    # Backfill known records by URL pattern
    op.execute("""
        UPDATE reports SET article_type = 'event'
        WHERE original_url ~ '/event[s]?/'
    """)
    op.execute("""
        UPDATE reports SET article_type = 'podcast'
        WHERE original_url ~ '/podcast[s]?/'
    """)
    op.execute("""
        UPDATE reports SET article_type = 'video'
        WHERE original_url ~ '/video[s]?/'
           OR original_url ~ '/webinar[s]?/'
    """)


def downgrade() -> None:
    op.drop_index('ix_reports_article_type', 'reports')
    op.drop_column('reports', 'article_type')
