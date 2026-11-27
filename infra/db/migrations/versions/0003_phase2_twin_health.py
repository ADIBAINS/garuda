"""Create Phase 2 twin, health, journal, and audit persistence."""

import sqlalchemy as sa
from alembic import op

revision = "0003_phase2_twin_health"
down_revision = "0002_phase1_telemetry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create mission-time hypertables and durable bounded-runtime evidence."""
    for table in ("twin_snapshots", "health_snapshots"):
        op.create_table(
            table,
            sa.Column("mission_id", sa.Uuid(), nullable=False),
            sa.Column("mission_time_us", sa.BigInteger(), nullable=False),
            sa.Column("sequence", sa.BigInteger(), nullable=False),
            sa.Column("source_timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("ingest_timestamp", sa.DateTime(timezone=True), nullable=False),
            sa.Column("schema_version", sa.Text(), nullable=False),
            sa.Column("config_version", sa.Text(), nullable=False),
            sa.Column("model_version", sa.Text()),
            sa.Column("provenance", sa.Text(), nullable=False),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.PrimaryKeyConstraint("mission_id", "mission_time_us", "sequence"),
        )
        op.create_index(f"ix_{table}_mission_time", table, ["mission_id", "mission_time_us"])
        op.execute(
            f"SELECT create_hypertable('{table}', by_range('mission_time_us'), if_not_exists => TRUE)"
        )
    op.create_table(
        "audit_records",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("mission_id", sa.Uuid()),
        sa.Column("payload_json", sa.Text(), nullable=False),
    )
    op.create_table(
        "stream_journal",
        sa.Column("stream_sequence", sa.BigInteger(), primary_key=True),
        sa.Column("emitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("mission_id", sa.Uuid()),
        sa.Column("payload_json", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    """Drop Phase 2 persistence objects."""
    op.drop_table("stream_journal")
    op.drop_table("audit_records")
    op.drop_table("health_snapshots")
    op.drop_table("twin_snapshots")
