"""Add ENE Phase B tables (ene_stp_states, ene_dhcp_states, ene_acl_states)

Revision ID: 20261202_0002_ene_phase_b
Revises: 20261202_0001_ene_phase_a
Create Date: 2026-12-02 23:15:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0002_ene_phase_b"
down_revision: Union[str, None] = "20261202_0001_ene_phase_a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # Engine 3: STP Engine State Table
    # ------------------------------------------------------------------
    op.create_table(
        "ene_stp_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_revision", sa.Integer(), nullable=False),
        sa.Column("stp_mode", sa.String(length=32), nullable=False, server_default="pvst"),
        sa.Column("vlan_topologies_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("port_states_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("root_bridges_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("events_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("fault_signatures_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("converged", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", "snapshot_revision", name="uq_ene_stp_session_rev"),
    )
    op.create_index("ix_ene_stp_states_session_id", "ene_stp_states", ["session_id"])

    # ------------------------------------------------------------------
    # Engine 4: DHCP Engine State Table
    # ------------------------------------------------------------------
    op.create_table(
        "ene_dhcp_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_revision", sa.Integer(), nullable=False),
        sa.Column("pools_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("excluded_ranges_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("bindings_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("relay_agents_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("statistics_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("fault_signatures_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", name="uq_ene_dhcp_session"),
    )
    op.create_index("ix_ene_dhcp_states_session_id", "ene_dhcp_states", ["session_id"])

    # ------------------------------------------------------------------
    # Engine 5: ACL Engine State Table
    # ------------------------------------------------------------------
    op.create_table(
        "ene_acl_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_revision", sa.Integer(), nullable=False),
        sa.Column("node_acls_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("interface_bindings_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("hit_counters_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("fault_signatures_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", name="uq_ene_acl_session"),
    )
    op.create_index("ix_ene_acl_states_session_id", "ene_acl_states", ["session_id"])


def downgrade() -> None:
    op.drop_table("ene_acl_states")
    op.drop_table("ene_dhcp_states")
    op.drop_table("ene_stp_states")
