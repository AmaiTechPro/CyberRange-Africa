"""Add ENE Phase C tables (ene_ospf_states, ene_hsrp_states, ene_nat_states)

Revision ID: 20261202_0003_ene_phase_c
Revises: 20261202_0002_ene_phase_b
Create Date: 2026-12-02 23:45:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0003_ene_phase_c"
down_revision: Union[str, None] = "20261202_0002_ene_phase_b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # Engine 6: OSPF Engine State Table
    # ------------------------------------------------------------------
    op.create_table(
        "ene_ospf_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_revision", sa.Integer(), nullable=False),
        sa.Column("processes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("interfaces_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("neighbors_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("lsdb_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("spf_routes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("spf_runs", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("events_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("fault_signatures_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("converged", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", "snapshot_revision", name="uq_ene_ospf_session_rev"),
    )
    op.create_index("ix_ene_ospf_states_session_id", "ene_ospf_states", ["session_id"])

    # ------------------------------------------------------------------
    # Engine 7: HSRP Engine State Table
    # ------------------------------------------------------------------
    op.create_table(
        "ene_hsrp_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_revision", sa.Integer(), nullable=False),
        sa.Column("groups_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("members_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("tracking_objects_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("events_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("fault_signatures_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", "snapshot_revision", name="uq_ene_hsrp_session_rev"),
    )
    op.create_index("ix_ene_hsrp_states_session_id", "ene_hsrp_states", ["session_id"])

    # ------------------------------------------------------------------
    # Engine 8: NAT Engine State Table
    # ------------------------------------------------------------------
    op.create_table(
        "ene_nat_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_revision", sa.Integer(), nullable=False),
        sa.Column("interface_roles_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("pools_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("rules_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("translations_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("statistics_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("events_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("fault_signatures_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", name="uq_ene_nat_session"),
    )
    op.create_index("ix_ene_nat_states_session_id", "ene_nat_states", ["session_id"])


def downgrade() -> None:
    op.drop_table("ene_nat_states")
    op.drop_table("ene_hsrp_states")
    op.drop_table("ene_ospf_states")
