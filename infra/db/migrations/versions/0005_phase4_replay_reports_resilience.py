"""Persist replay sessions, report manifests, and recovery audit state."""
# ruff: noqa: D101, D102, D103, D107

import sqlalchemy as sa
from alembic import op

revision = "0005_phase4_replay_reports_resilience"
down_revision = "0004_phase3_analytics"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Alembic creates version_num as VARCHAR(32), while this revision id is
    # longer. Widen it before Alembic stamps this migration at the end.
    op.alter_column(
        "alembic_version",
        "version_num",
        existing_type=sa.String(length=32),
        type_=sa.String(length=128),
    )
    op.create_table(
        "replay_sessions",
        sa.Column("replay_id", sa.Uuid(), primary_key=True),
        sa.Column("mission_id", sa.Uuid(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("speed", sa.Integer(), nullable=False),
        sa.Column("mission_time_us", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("frames_replayed", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("speed IN (1,2,5,10)", name="ck_replay_speed"),
    )
    op.create_index("ix_replay_mission_time", "replay_sessions", ["mission_id", "mission_time_us"])
    op.create_table(
        "report_manifests",
        sa.Column("report_id", sa.Uuid(), primary_key=True),
        sa.Column("mission_id", sa.Uuid(), nullable=False),
        sa.Column("state", sa.Text(), nullable=False),
        sa.Column("manifest_json", sa.Text(), nullable=False),
        sa.Column("manifest_sha256", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_report_mission", "report_manifests", ["mission_id", "created_at"])
    op.create_table(
        "persistence_recovery_audit",
        sa.Column("ordinal", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("event", sa.Text(), nullable=False),
        sa.Column("idempotency_key", sa.Text()),
        sa.Column("checksum", sa.String(64)),
        sa.Column("source_mission_time_us", sa.BigInteger()),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_recovery_source_order",
        "persistence_recovery_audit",
        ["source_mission_time_us", "ordinal"],
    )


def downgrade() -> None:
    op.drop_table("persistence_recovery_audit")
    op.drop_table("report_manifests")
    op.drop_table("replay_sessions")
