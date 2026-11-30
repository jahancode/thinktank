"""Restore translation model defaults in databases initialized by the ORM."""

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    defaults = {
        "id": "gen_random_uuid()",
        "pricing_prompt": "'0'::numeric",
        "pricing_completion": "'0'::numeric",
        "is_enabled": "true",
        "is_free": "false",
        "sort_order": "0",
    }
    for column, default in defaults.items():
        op.alter_column("translation_models", column, server_default=sa.text(default))


def downgrade() -> None:
    # These defaults are already part of revision 0003's schema.
    pass
