"""Initial schema with all core tables.

Revision ID: 0001
Revises:
Create Date: 2026-01-08

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create ENUM types
    op.execute("CREATE TYPE user_role AS ENUM ('user', 'admin', 'super_admin')")
    op.execute("CREATE TYPE subscription_tier AS ENUM ('free', 'pro', 'enterprise')")
    op.execute("CREATE TYPE subscription_status AS ENUM ('active', 'cancelled', 'past_due', 'trialing')")
    op.execute("CREATE TYPE digest_frequency AS ENUM ('realtime', 'daily', 'weekly', 'none')")
    op.execute("CREATE TYPE source_category AS ENUM ('us_domestic', 'us_foreign_policy', 'european', 'israeli', 'other')")
    op.execute("CREATE TYPE content_type AS ENUM ('full', 'summary', 'abstract')")
    op.execute("CREATE TYPE report_status AS ENUM ('pending', 'processing', 'translated', 'failed', 'archived')")
    op.execute("CREATE TYPE notification_type AS ENUM ('email', 'telegram', 'push', 'in_app')")

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('password_hash', sa.String(255), nullable=True),
        sa.Column('full_name', sa.String(255), nullable=True),
        sa.Column('avatar_url', sa.String(), nullable=True),
        sa.Column('role', postgresql.ENUM('user', 'admin', 'super_admin', name='user_role', create_type=False), nullable=False, server_default='user'),
        # Subscription
        sa.Column('subscription_tier', postgresql.ENUM('free', 'pro', 'enterprise', name='subscription_tier', create_type=False), nullable=False, server_default='free'),
        sa.Column('subscription_status', postgresql.ENUM('active', 'cancelled', 'past_due', 'trialing', name='subscription_status', create_type=False), nullable=False, server_default='active'),
        sa.Column('subscription_started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('subscription_ends_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('stripe_customer_id', sa.String(255), nullable=True),
        sa.Column('stripe_subscription_id', sa.String(255), nullable=True),
        # Preferences
        sa.Column('preferred_language', sa.String(10), nullable=False, server_default='fa'),
        sa.Column('digest_frequency', postgresql.ENUM('realtime', 'daily', 'weekly', 'none', name='digest_frequency', create_type=False), nullable=False, server_default='daily'),
        sa.Column('timezone', sa.String(50), nullable=False, server_default='Asia/Tehran'),
        # Quotas
        sa.Column('reports_viewed_this_month', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('pdfs_downloaded_this_month', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('api_calls_this_month', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('quota_reset_at', sa.DateTime(timezone=True), nullable=True),
        # OAuth
        sa.Column('google_id', sa.String(255), nullable=True, unique=True),
        # Telegram
        sa.Column('telegram_chat_id', sa.BigInteger(), nullable=True),
        sa.Column('telegram_username', sa.String(255), nullable=True),
        sa.Column('telegram_verified', sa.Boolean(), nullable=False, server_default='false'),
        # Metadata
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_verified', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # Create sources table
    op.create_table(
        'sources',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(100), nullable=False, unique=True, index=True),
        sa.Column('base_url', sa.Text(), nullable=False),
        sa.Column('rss_url', sa.Text(), nullable=True),
        sa.Column('logo_url', sa.Text(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('category', postgresql.ENUM('us_domestic', 'us_foreign_policy', 'european', 'israeli', 'other', name='source_category', create_type=False), nullable=True),
        sa.Column('country', sa.String(100), nullable=True),
        sa.Column('crawler_config', postgresql.JSONB(), nullable=False, server_default='{}'),
        # Status
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_crawled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_success_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('consecutive_failures', sa.Integer(), nullable=False, server_default='0'),
        # Metadata
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # Create reports table
    op.create_table(
        'reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('source_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sources.id'), nullable=False, index=True),
        # Original content
        sa.Column('original_url', sa.Text(), nullable=False, unique=True, index=True),
        sa.Column('title_en', sa.Text(), nullable=False),
        sa.Column('content_en', sa.Text(), nullable=True),
        sa.Column('summary_en', sa.Text(), nullable=True),
        sa.Column('authors', postgresql.ARRAY(sa.Text()), nullable=True),
        # Translated content
        sa.Column('title_fa', sa.Text(), nullable=True),
        sa.Column('content_fa', sa.Text(), nullable=True),
        sa.Column('summary_fa', sa.Text(), nullable=True),
        # Metadata
        sa.Column('content_type', postgresql.ENUM('full', 'summary', 'abstract', name='content_type', create_type=False), nullable=False, server_default='full'),
        sa.Column('is_paid', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True, index=True),
        sa.Column('scraped_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        # Processing status
        sa.Column('status', postgresql.ENUM('pending', 'processing', 'translated', 'failed', 'archived', name='report_status', create_type=False), nullable=False, server_default='pending', index=True),
        sa.Column('translation_model', sa.String(50), nullable=True),
        sa.Column('translation_cost', sa.Numeric(10, 6), nullable=True),
        sa.Column('processing_error', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        # Generated assets
        sa.Column('pdf_path', sa.Text(), nullable=True),
        sa.Column('pdf_generated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('thumbnail_url', sa.Text(), nullable=True),
        # Analytics
        sa.Column('word_count', sa.Integer(), nullable=True),
        sa.Column('read_time_minutes', sa.Integer(), nullable=True),
        sa.Column('view_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('save_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('share_count', sa.Integer(), nullable=False, server_default='0'),
        # Full-text search
        sa.Column('search_vector', postgresql.TSVECTOR(), nullable=True),
        # Timestamps
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # Create tags table
    op.create_table(
        'tags',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name_en', sa.String(100), nullable=False),
        sa.Column('name_fa', sa.String(100), nullable=True),
        sa.Column('slug', sa.String(100), nullable=False, unique=True, index=True),
        sa.Column('category', sa.String(50), nullable=True, index=True),
        sa.Column('parent_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tags.id'), nullable=True),
        sa.Column('usage_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # Create report_tags table (many-to-many)
    op.create_table(
        'report_tags',
        sa.Column('report_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('reports.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('tag_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='1.0'),
        sa.Column('is_manual', sa.Boolean(), nullable=False, server_default='false'),
    )

    # Create user_alerts table
    op.create_table(
        'user_alerts',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('keyword', sa.String(255), nullable=False),
        sa.Column('keyword_fa', sa.String(255), nullable=True),
        sa.Column('source_ids', postgresql.ARRAY(postgresql.UUID(as_uuid=True)), nullable=True),
        sa.Column('tag_ids', postgresql.ARRAY(postgresql.UUID(as_uuid=True)), nullable=True),
        sa.Column('notification_channels', postgresql.ARRAY(sa.String()), nullable=False, server_default=sa.text("ARRAY['email']::varchar[]")),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('last_triggered_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('trigger_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # Create notifications table
    op.create_table(
        'notifications',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('type', postgresql.ENUM('email', 'telegram', 'push', 'in_app', name='notification_type', create_type=False), nullable=False),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('body', sa.Text(), nullable=True),
        sa.Column('data', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('report_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('reports.id'), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='false', index=True),
        sa.Column('sent_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
    )

    # Create user_saved_reports table (for saving/bookmarking reports)
    op.create_table(
        'user_saved_reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('report_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('reports.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.UniqueConstraint('user_id', 'report_id', name='uq_user_saved_reports'),
    )

    # Create indexes for full-text search
    op.create_index('ix_reports_search_vector', 'reports', ['search_vector'], postgresql_using='gin')

    # Create trigger function for updating search_vector
    op.execute("""
        CREATE OR REPLACE FUNCTION reports_search_vector_update() RETURNS trigger AS $$
        BEGIN
            NEW.search_vector :=
                setweight(to_tsvector('english', coalesce(NEW.title_en, '')), 'A') ||
                setweight(to_tsvector('english', coalesce(NEW.summary_en, '')), 'B') ||
                setweight(to_tsvector('english', coalesce(NEW.content_en, '')), 'C');
            RETURN NEW;
        END
        $$ LANGUAGE plpgsql;
    """)

    # Create trigger for auto-updating search_vector
    op.execute("""
        CREATE TRIGGER reports_search_vector_trigger
        BEFORE INSERT OR UPDATE OF title_en, summary_en, content_en
        ON reports
        FOR EACH ROW
        EXECUTE FUNCTION reports_search_vector_update();
    """)

    # Create trigger function for updated_at timestamps
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column() RETURNS trigger AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END
        $$ LANGUAGE plpgsql;
    """)

    # Add updated_at triggers to relevant tables
    for table in ['users', 'sources', 'reports']:
        op.execute(f"""
            CREATE TRIGGER {table}_updated_at_trigger
            BEFORE UPDATE ON {table}
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column();
        """)


def downgrade() -> None:
    # Drop triggers
    for table in ['users', 'sources', 'reports']:
        op.execute(f"DROP TRIGGER IF EXISTS {table}_updated_at_trigger ON {table}")
    op.execute("DROP TRIGGER IF EXISTS reports_search_vector_trigger ON reports")

    # Drop functions
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column()")
    op.execute("DROP FUNCTION IF EXISTS reports_search_vector_update()")

    # Drop indexes
    op.drop_index('ix_reports_search_vector', 'reports')

    # Drop tables in reverse order (respecting foreign keys)
    op.drop_table('user_saved_reports')
    op.drop_table('notifications')
    op.drop_table('user_alerts')
    op.drop_table('report_tags')
    op.drop_table('tags')
    op.drop_table('reports')
    op.drop_table('sources')
    op.drop_table('users')

    # Drop ENUM types
    op.execute("DROP TYPE IF EXISTS notification_type")
    op.execute("DROP TYPE IF EXISTS report_status")
    op.execute("DROP TYPE IF EXISTS content_type")
    op.execute("DROP TYPE IF EXISTS source_category")
    op.execute("DROP TYPE IF EXISTS digest_frequency")
    op.execute("DROP TYPE IF EXISTS subscription_status")
    op.execute("DROP TYPE IF EXISTS subscription_tier")
    op.execute("DROP TYPE IF EXISTS user_role")
