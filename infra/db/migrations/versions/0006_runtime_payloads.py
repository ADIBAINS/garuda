"""Complete durable runtime payloads for restart-safe dashboard history."""

import sqlalchemy as sa
from alembic import op

revision = "0006_runtime_payloads"
down_revision = "0005_phase4_replay_reports_resilience"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add full contract payloads alongside the indexed runtime columns."""
    op.add_column("missions", sa.Column("mission_json", sa.Text(), nullable=True))
    op.add_column("missions", sa.Column("status_json", sa.Text(), nullable=True))
    op.add_column(
        "telemetry_samples",
        sa.Column("payload_json", sa.Text(), nullable=True),
    )
    op.create_table(
        "runtime_counters",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    """Remove restart metadata while preserving the original runtime tables."""
    op.drop_table("runtime_counters")
    op.drop_column("telemetry_samples", "payload_json")
    op.drop_column("missions", "status_json")
    op.drop_column("missions", "mission_json")
