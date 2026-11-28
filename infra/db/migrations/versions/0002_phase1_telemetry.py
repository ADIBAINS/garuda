"""Create Phase 1 relational telemetry and isolated truth storage."""

import sqlalchemy as sa
from alembic import op

revision = "0002_phase1_telemetry"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create mission, raw, telemetry, quarantine, and offline truth tables."""
    op.create_table(
        "missions",
        sa.Column("mission_id", sa.Uuid(), primary_key=True),
        sa.Column("mission_key", sa.BigInteger(), nullable=False, unique=True),
        sa.Column("config_json", sa.Text(), nullable=False),
    )
    op.create_table(
        "raw_frames",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("mission_id", sa.Uuid(), sa.ForeignKey("missions.mission_id"), nullable=False),
        sa.Column("mission_time_us", sa.BigInteger(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("can_id", sa.Integer(), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("ingest_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("mission_id", "sequence", "can_id", name="uq_raw_identity"),
    )
    op.create_table(
        "telemetry_samples",
        sa.Column("mission_id", sa.Uuid(), nullable=False),
        sa.Column("mission_time_us", sa.BigInteger(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("can_id", sa.Integer(), nullable=False),
        sa.Column("channel", sa.String(64), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(16), nullable=False),
        sa.Column("ingest_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("mission_id", "mission_time_us", "sequence", "channel"),
        sa.UniqueConstraint(
            "mission_id",
            "mission_time_us",
            "sequence",
            "can_id",
            "channel",
            name="uq_sample_identity",
        ),
    )
    op.create_index(
        "ix_telemetry_mission_time", "telemetry_samples", ["mission_id", "mission_time_us"]
    )
    op.execute(
        "SELECT create_hypertable('telemetry_samples', by_range('mission_time_us', 60000000::bigint), if_not_exists => TRUE)"
    )
    op.create_table(
        "quarantine_records",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column("mission_id", sa.Uuid()),
        sa.Column("reason", sa.String(64), nullable=False),
        sa.Column("raw_data", sa.LargeBinary(), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.execute("CREATE SCHEMA IF NOT EXISTS simulation_truth")
    op.create_table(
        "simulation_truth",
        sa.Column("mission_id", sa.Uuid(), primary_key=True),
        sa.Column("mission_time_us", sa.BigInteger(), primary_key=True),
        sa.Column("truth_json", sa.Text(), nullable=False),
        schema="simulation_truth",
    )


def downgrade() -> None:
    """Drop Phase 1 objects."""
    op.drop_table("simulation_truth", schema="simulation_truth")
    op.execute("DROP SCHEMA IF EXISTS simulation_truth")
    op.drop_table("quarantine_records")
    op.drop_table("telemetry_samples")
    op.drop_table("raw_frames")
    op.drop_table("missions")
