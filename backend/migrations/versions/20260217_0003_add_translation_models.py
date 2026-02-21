"""Add translation_models table for admin-managed LLM selection.

Revision ID: 0003
Revises: 0002
Create Date: 2026-02-17

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers, used by Alembic.
revision: str = '0003'
down_revision: Union[str, None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Use if_not_exists for safety (table may have been created by SQLAlchemy create_all)
    op.create_table(
        'translation_models',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('model_id', sa.String(255), nullable=False),
        sa.Column('display_name', sa.String(255), nullable=False),
        sa.Column('provider', sa.String(100), nullable=False),
        sa.Column('pricing_prompt', sa.Numeric(12, 6), nullable=False, server_default='0'),
        sa.Column('pricing_completion', sa.Numeric(12, 6), nullable=False, server_default='0'),
        sa.Column('context_length', sa.Integer(), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=False, server_default=sa.text('true')),
        sa.Column('is_free', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_index('ix_translation_models_model_id', 'translation_models', ['model_id'], unique=True, if_not_exists=True)
    op.create_index('ix_translation_models_is_enabled', 'translation_models', ['is_enabled'], if_not_exists=True)

    # Seed with the 6 currently hardcoded models (ON CONFLICT skip if already seeded)
    op.execute("""
        INSERT INTO translation_models (id, model_id, display_name, provider, pricing_prompt, pricing_completion, is_enabled, is_free, sort_order)
        VALUES
            (gen_random_uuid(), 'google/gemini-2.5-flash-lite', 'Gemini 2.5 Flash Lite', 'google', 0, 0, true, true, 0),
            (gen_random_uuid(), 'google/gemini-2.5-flash', 'Gemini 2.5 Flash', 'google', 0.15, 0.60, true, false, 1),
            (gen_random_uuid(), 'google/gemini-2.0-flash-001', 'Gemini 2.0 Flash', 'google', 0.10, 0.40, true, false, 2),
            (gen_random_uuid(), 'anthropic/claude-3.5-sonnet', 'Claude 3.5 Sonnet', 'anthropic', 3.00, 15.00, true, false, 3),
            (gen_random_uuid(), 'openai/gpt-4o-mini', 'GPT-4o Mini', 'openai', 0.15, 0.60, true, false, 4),
            (gen_random_uuid(), 'openai/gpt-4o', 'GPT-4o', 'openai', 2.50, 10.00, true, false, 5)
        ON CONFLICT (model_id) DO NOTHING
    """)


def downgrade() -> None:
    op.drop_index('ix_translation_models_is_enabled', 'translation_models')
    op.drop_index('ix_translation_models_model_id', 'translation_models')
    op.drop_table('translation_models')
