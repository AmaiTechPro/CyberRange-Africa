"""Add ENE Phase E tables (ene_ts_scenarios, ene_ts_attempts, ene_ts_readiness)

Revision ID: 20261202_0005_ene_phase_e
Revises: 20261202_0004_ene_phase_d
Create Date: 2026-12-03 00:05:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0005_ene_phase_e"
down_revision: Union[str, None] = "20261202_0004_ene_phase_d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # Engine 10: Troubleshooting Scenarios Table
    # ------------------------------------------------------------------
    op.create_table(
        "ene_ts_scenarios",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False, server_default="GUIDED"),
        sa.Column("difficulty", sa.String(length=16), nullable=False, server_default="ASSOCIATE"),
        sa.Column("ccna_domain", sa.String(length=64), nullable=False),
        sa.Column("ccna_objective", sa.String(length=160), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("injected_faults_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("expected_symptoms_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("expected_investigation_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("expected_fixes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("expected_verification_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("progressive_hints_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("boson_explanation_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_ene_ts_scenarios_session_id", "ene_ts_scenarios", ["session_id"])

    # ------------------------------------------------------------------
    # Engine 10: Student Troubleshooting Attempts & Grading Records
    # ------------------------------------------------------------------
    op.create_table(
        "ene_ts_attempts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("scenario_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("student_id", sa.String(length=128), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("hints_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("resolution_seconds", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("commands_used_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("verifications_performed_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("verification_results_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("passed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("score_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("xp_awarded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skill_rating", sa.String(length=32), nullable=False, server_default="APPRENTICE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["scenario_id"], ["ene_ts_scenarios.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_ene_ts_attempts_student_id", "ene_ts_attempts", ["student_id"])
    op.create_index("ix_ene_ts_attempts_scenario_id", "ene_ts_attempts", ["scenario_id"])

    # ------------------------------------------------------------------
    # Engine 10: Per-Student Certification & Technology Readiness Analytics
    # ------------------------------------------------------------------
    op.create_table(
        "ene_ts_readiness",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("student_id", sa.String(length=128), nullable=False),
        sa.Column("total_xp", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("skill_rating", sa.String(length=32), nullable=False, server_default="APPRENTICE"),
        sa.Column("scenarios_completed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("avg_resolution_seconds", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("overall_readiness_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("technology_scores_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("error_frequency_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("weak_areas_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.UniqueConstraint("student_id", name="uq_ene_ts_readiness_student"),
    )
    op.create_index("ix_ene_ts_readiness_student_id", "ene_ts_readiness", ["student_id"])


def downgrade() -> None:
    op.drop_table("ene_ts_readiness")
    op.drop_table("ene_ts_attempts")
    op.drop_table("ene_ts_scenarios")
