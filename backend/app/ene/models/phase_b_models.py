from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain import Base


class ENESTPState(Base):
    """Engine 3: Per-snapshot Spanning Tree Protocol convergence state (PVST+ / Rapid-PVST+ / MST-ready)."""

    __tablename__ = "ene_stp_states"
    __table_args__ = (
        UniqueConstraint("session_id", "snapshot_revision", name="uq_ene_stp_session_rev"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    stp_mode: Mapped[str] = mapped_column(String(32), default="pvst", nullable=False)

    vlan_topologies_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    port_states_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    root_bridges_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    events_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    fault_signatures_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    converged: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ENEDHCPState(Base):
    """Engine 4: DHCP Server Pools, Excluded Ranges, Active/Expired Bindings, Relay Agents & Stats."""

    __tablename__ = "ene_dhcp_states"
    __table_args__ = (
        UniqueConstraint("session_id", name="uq_ene_dhcp_session"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    pools_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    excluded_ranges_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    bindings_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    relay_agents_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    statistics_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    fault_signatures_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class ENEACLState(Base):
    """Engine 5: Standard/Extended/Named IPv4 (and IPv6-ready) ACLs, Interface Bindings & Hit Counters."""

    __tablename__ = "ene_acl_states"
    __table_args__ = (
        UniqueConstraint("session_id", name="uq_ene_acl_session"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    node_acls_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    interface_bindings_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    hit_counters_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    fault_signatures_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
