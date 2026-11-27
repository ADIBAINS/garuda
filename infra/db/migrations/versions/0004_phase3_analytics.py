"""Persist Phase 3 model, detected events, RUL, advisories and audit acknowledgements."""
# ruff: noqa: D101, D102, D103, D107

import sqlalchemy as sa
from alembic import op

revision = "0004_phase3_analytics"
down_revision = "0003_phase2_twin_health"
branch_labels = None
depends_on = None


def upgrade() -> None:
    for table in ("fault_events", "rul_estimates", "advisories", "model_records"):
        op.create_table(
            table,
            sa.Column("id", sa.Text(), primary_key=True),
            sa.Column("mission_id", sa.Uuid()),
            sa.Column("mission_time_us", sa.BigInteger()),
            sa.Column("version", sa.Text(), nullable=False),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index(f"ix_{table}_mission_time", table, ["mission_id", "mission_time_us"])
    op.create_table(
        "event_acknowledgements",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("event_id", sa.Text(), nullable=False),
        sa.Column("actor", sa.Text(), nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("event_acknowledgements")
    for table in reversed(("fault_events", "rul_estimates", "advisories", "model_records")):
        op.drop_table(table)
