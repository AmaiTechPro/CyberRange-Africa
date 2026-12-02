"""Add ENE Phase D tables (ene_packet_traces, ene_packet_flow_states)

Revision ID: 20261202_0004_ene_phase_d
Revises: 20261202_0003_ene_phase_c
Create Date: 2026-12-02 23:55:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0004_ene_phase_d"
down_revision: Union[str, None] = "20261202_0003_ene_phase_c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # Engine 9: Persisted Packet Trace Records
    # ------------------------------------------------------------------
    op.create_table(
        "ene_packet_traces",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.String(length=128), nullable=True),
        sa.Column("initiation_type", sa.String(length=32), nullable=False, server_default="INTERACTIVE"),
        sa.Column("trace_mode", sa.String(length=16), nullable=False, server_default="CCNA"),
        sa.Column("source_node", sa.String(length=128), nullable=False),
        sa.Column("source_ip", sa.String(length=64), nullable=False),
        sa.Column("destination_target", sa.String(length=128), nullable=False),
        sa.Column("destination_ip", sa.String(length=64), nullable=False),
        sa.Column("protocol", sa.String(length=24), nullable=False),
        sa.Column("src_port", sa.Integer(), nullable=True),
        sa.Column("dst_port", sa.Integer(), nullable=True),
        sa.Column("verdict", sa.String(length=32), nullable=False),
        sa.Column("final_result", sa.Text(), nullable=False),
        sa.Column("duration_ms", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("hops_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("protocol_visualizations_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("topology_overlay_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("ccna_learning_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_ene_packet_traces_session_id", "ene_packet_traces", ["session_id"])
    op.create_index("ix_ene_packet_traces_verdict", "ene_packet_traces", ["verdict"])

    # ------------------------------------------------------------------
    # Engine 9: Session Packet Flow State & Latest Overlay Cache
    # ------------------------------------------------------------------
    op.create_table(
        "ene_packet_flow_states",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("last_trace_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("total_traces", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("delivered_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("dropped_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("active_overlay_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("arp_cache_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["lab_sessions.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("session_id", name="uq_ene_packet_flow_session"),
    )
    op.create_index("ix_ene_packet_flow_states_session_id", "ene_packet_flow_states", ["session_id"])


def downgrade() -> None:
    op.drop_table("ene_packet_flow_states")
    op.drop_table("ene_packet_traces")
