"""Add ENE Phase A tables (ene_config_*, ene_network_*, ene_device_*, ene_topology_*)

Revision ID: 20261202_0001_ene_phase_a
Revises: 
Create Date: 2026-12-02 22:45:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0001_ene_phase_a"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # Engine 0: Configuration Registry Engine Tables
    # ------------------------------------------------------------------
    op.create_table(
        "ene_config_registries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("node_name", sa.String(length=128), nullable=False),
        sa.Column("device_role", sa.String(length=64), nullable=False, server_default="router"),
        sa.Column("running_config_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("startup_config_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("parsed_running_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("parsed_startup_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("running_hash", sa.String(length=64), nullable=False),
        sa.Column("startup_hash", sa.String(length=64), nullable=False),
        sa.Column("is_dirty", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("current_revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", "node_name", name="uq_ene_cfg_reg_session_node"),
    )
    op.create_index("ix_ene_config_registries_session_id", "ene_config_registries", ["session_id"])

    op.create_table(
        "ene_config_revisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("registry_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("target_store", sa.String(length=32), nullable=False),
        sa.Column("action_label", sa.String(length=128), nullable=False),
        sa.Column("config_text", sa.Text(), nullable=False),
        sa.Column("parsed_config_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("config_hash", sa.String(length=64), nullable=False),
        sa.Column("created_by", sa.String(length=128), nullable=False, server_default="system"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["registry_id"], ["ene_config_registries.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("registry_id", "revision_number", name="uq_ene_cfg_rev_num"),
    )
    op.create_index("ix_ene_config_revisions_registry_id", "ene_config_revisions", ["registry_id"])

    op.create_table(
        "ene_command_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("registry_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sequence_num", sa.Integer(), nullable=False),
        sa.Column("cli_mode", sa.String(length=64), nullable=False, server_default="config"),
        sa.Column("command_text", sa.Text(), nullable=False),
        sa.Column("accepted", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("actor", sa.String(length=128), nullable=False, server_default="student"),
        sa.Column("executed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["registry_id"], ["ene_config_registries.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_ene_command_history_registry_id", "ene_command_history", ["registry_id"])

    # ------------------------------------------------------------------
    # Engine 1: Network State Engine Tables
    # ------------------------------------------------------------------
    op.create_table(
        "ene_network_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("trigger_source", sa.String(length=64), nullable=False),
        sa.Column("convergence_status", sa.String(length=32), nullable=False, server_default="CONVERGED"),
        sa.Column("global_rib_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("state_checksum", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", "revision", name="uq_ene_net_snap_session_rev"),
    )
    op.create_index("ix_ene_network_snapshots_session_id", "ene_network_snapshots", ["session_id"])

    op.create_table(
        "ene_device_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("snapshot_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("node_name", sa.String(length=128), nullable=False),
        sa.Column("device_role", sa.String(length=64), nullable=False),
        sa.Column("config_running_hash", sa.String(length=64), nullable=False),
        sa.Column("interfaces_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("rib_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("fib_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("arp_table_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("mac_table_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("protocol_runtime_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.ForeignKeyConstraint(["snapshot_id"], ["ene_network_snapshots.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("snapshot_id", "node_name", name="uq_ene_dev_state_snap_node"),
    )
    op.create_index("ix_ene_device_states_snapshot_id", "ene_device_states", ["snapshot_id"])

    # ------------------------------------------------------------------
    # Engine 2: Topology Engine Tables
    # ------------------------------------------------------------------
    op.create_table(
        "ene_topology_graphs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("snapshot_revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("adjacency_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("broadcast_domains_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("l3_subnets_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", name="uq_ene_topo_graph_session"),
    )
    op.create_index("ix_ene_topology_graphs_session_id", "ene_topology_graphs", ["session_id"])

    op.create_table(
        "ene_topology_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("graph_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("link_id", sa.String(length=128), nullable=False),
        sa.Column("src_node", sa.String(length=128), nullable=False),
        sa.Column("src_if", sa.String(length=64), nullable=False),
        sa.Column("dst_node", sa.String(length=128), nullable=False),
        sa.Column("dst_if", sa.String(length=64), nullable=False),
        sa.Column("admin_up", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("oper_up", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("l2_attributes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("l3_attributes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.ForeignKeyConstraint(["graph_id"], ["ene_topology_graphs.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("graph_id", "link_id", name="uq_ene_topo_link_id"),
    )
    op.create_index("ix_ene_topology_links_graph_id", "ene_topology_links", ["graph_id"])


def downgrade() -> None:
    op.drop_table("ene_topology_links")
    op.drop_table("ene_topology_graphs")
    op.drop_table("ene_device_states")
    op.drop_table("ene_network_snapshots")
    op.drop_table("ene_command_history")
    op.drop_table("ene_config_revisions")
    op.drop_table("ene_config_registries")
