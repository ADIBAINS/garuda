"""Allow the full unsigned 32-bit mission wire-key range."""

import sqlalchemy as sa
from alembic import op

revision = "0007_mission_key_bigint"
down_revision = "0006_runtime_payloads"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Widen persisted mission keys without changing their values."""
    op.alter_column(
        "missions",
        "mission_key",
        existing_type=sa.Integer(),
        type_=sa.BigInteger(),
        postgresql_using="mission_key::bigint",
    )


def downgrade() -> None:
    """Restore the original signed 32-bit mission-key type."""
    op.alter_column(
        "missions",
        "mission_key",
        existing_type=sa.BigInteger(),
        type_=sa.Integer(),
        postgresql_using="mission_key::integer",
    )
