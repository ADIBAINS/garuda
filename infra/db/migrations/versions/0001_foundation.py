"""Create TimescaleDB extension and foundation version registry."""

import sqlalchemy as sa
from alembic import op

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Install TimescaleDB and create the version registry."""
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb")
    op.create_table(
        "component_versions",
        sa.Column("component", sa.Text(), primary_key=True),
        sa.Column("version", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=True),
        sa.Column("synthetic", sa.Boolean(), nullable=False, server_default=sa.true()),
    )


def downgrade() -> None:
    """Drop foundation-owned tables while preserving the extension."""
    op.drop_table("component_versions")
