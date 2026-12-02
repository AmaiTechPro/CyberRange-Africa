from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.domain import Base


class ENEConfigRegistry(Base):
    """Engine 0 Master Store: Separates declarative IOS running-config & startup-config from runtime state."""

    __tablename__ = "ene_config_registries"
    __table_args__ = (
        UniqueConstraint("session_id", "node_name", name="uq_ene_cfg_reg_session_node"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    node_name: Mapped[str] = mapped_column(String(128), nullable=False)
    device_role: Mapped[str] = mapped_column(String(64), default="router", nullable=False)

    running_config_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    startup_config_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    parsed_running_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    parsed_startup_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    running_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    startup_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    is_dirty: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    current_revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    revisions: Mapped[List["ENEConfigRevision"]] = relationship(
        back_populates="registry", cascade="all, delete-orphan", order_by="ENEConfigRevision.revision_number"
    )
    commands: Mapped[List["ENECommandHistory"]] = relationship(
        back_populates="registry", cascade="all, delete-orphan", order_by="ENECommandHistory.sequence_num"
    )


class ENEConfigRevision(Base):
    """Engine 0 Immutable Checkpoint: Supports rollback, write memory, and audit diffing."""

    __tablename__ = "ene_config_revisions"
    __table_args__ = (
        UniqueConstraint("registry_id", "revision_number", name="uq_ene_cfg_rev_num"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    registry_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ene_config_registries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    revision_number: Mapped[int] = mapped_column(Integer, nullable=False)
    target_store: Mapped[str] = mapped_column(String(32), nullable=False)  # RUNNING | STARTUP
    action_label: Mapped[str] = mapped_column(String(128), nullable=False)
    config_text: Mapped[str] = mapped_column(Text, nullable=False)
    parsed_config_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    config_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by: Mapped[str] = mapped_column(String(128), default="system", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    registry: Mapped["ENEConfigRegistry"] = relationship(back_populates="revisions")


class ENECommandHistory(Base):
    """Engine 0 Audit Trail: Sequential record of IOS CLI commands entered on a device."""

    __tablename__ = "ene_command_history"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    registry_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ene_config_registries.id", ondelete="CASCADE"), index=True, nullable=False
    )
    sequence_num: Mapped[int] = mapped_column(Integer, nullable=False)
    cli_mode: Mapped[str] = mapped_column(String(64), default="config", nullable=False)
    command_text: Mapped[str] = mapped_column(Text, nullable=False)
    accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    actor: Mapped[str] = mapped_column(String(128), default="student", nullable=False)
    executed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    registry: Mapped["ENEConfigRegistry"] = relationship(back_populates="commands")


class ENENetworkSnapshot(Base):
    """Engine 1 Runtime Snapshot: Point-in-time operational network state across all session nodes."""

    __tablename__ = "ene_network_snapshots"
    __table_args__ = (
        UniqueConstraint("session_id", "revision", name="uq_ene_net_snap_session_rev"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(64), nullable=False)
    convergence_status: Mapped[str] = mapped_column(String(32), default="CONVERGED", nullable=False)
    global_rib_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    state_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    devices: Mapped[List["ENEDeviceState"]] = relationship(
        back_populates="snapshot", cascade="all, delete-orphan"
    )


class ENEDeviceState(Base):
    """Engine 1 Runtime Node State: Operational FIB/RIB, ARP/MAC tables, and protocol runtime."""

    __tablename__ = "ene_device_states"
    __table_args__ = (
        UniqueConstraint("snapshot_id", "node_name", name="uq_ene_dev_state_snap_node"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ene_network_snapshots.id", ondelete="CASCADE"), index=True, nullable=False
    )
    node_name: Mapped[str] = mapped_column(String(128), nullable=False)
    device_role: Mapped[str] = mapped_column(String(64), nullable=False)
    config_running_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    interfaces_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    rib_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    fib_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    arp_table_json: Mapped[Dict[str, str]] = mapped_column(JSONB, default=dict, nullable=False)
    mac_table_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    protocol_runtime_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    snapshot: Mapped["ENENetworkSnapshot"] = relationship(back_populates="devices")


class ENETopologyGraph(Base):
    """Engine 2 Multi-Layer Topology Graph: Physical links, L2 broadcast domains, and L3 subnets."""

    __tablename__ = "ene_topology_graphs"
    __table_args__ = (
        UniqueConstraint("session_id", name="uq_ene_topo_graph_session"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    adjacency_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    broadcast_domains_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    l3_subnets_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    links: Mapped[List["ENETopologyLink"]] = relationship(
        back_populates="graph", cascade="all, delete-orphan"
    )


class ENETopologyLink(Base):
    """Engine 2 Link Edge: Point-to-point L1/L2/L3 link attributes between two device interfaces."""

    __tablename__ = "ene_topology_links"
    __table_args__ = (
        UniqueConstraint("graph_id", "link_id", name="uq_ene_topo_link_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    graph_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ene_topology_graphs.id", ondelete="CASCADE"), index=True, nullable=False
    )
    link_id: Mapped[str] = mapped_column(String(128), nullable=False)
    src_node: Mapped[str] = mapped_column(String(128), nullable=False)
    src_if: Mapped[str] = mapped_column(String(64), nullable=False)
    dst_node: Mapped[str] = mapped_column(String(128), nullable=False)
    dst_if: Mapped[str] = mapped_column(String(64), nullable=False)
    admin_up: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    oper_up: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    l2_attributes_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    l3_attributes_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    graph: Mapped["ENETopologyGraph"] = relationship(back_populates="links")
