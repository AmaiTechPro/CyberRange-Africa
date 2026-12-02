from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain import Base


class ENEOSPFState(Base):
    """Engine 6: OSPFv2 (Single-Area 0) + OSPFv3 foundation neighbors, LSDB, SPF runs & RIB routes."""

    __tablename__ = "ene_ospf_states"
    __table_args__ = (
        UniqueConstraint("session_id", "snapshot_revision", name="uq_ene_ospf_session_rev"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_revision: Mapped[int] = mapped_column(Integer, nullable=False)

    processes_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    interfaces_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    neighbors_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    lsdb_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    spf_routes_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    spf_runs: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    events_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    fault_signatures_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    converged: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ENEHSRPState(Base):
    """Engine 7: HSRPv1/v2 group elections, Active/Standby routers, Virtual MACs & interface tracking."""

    __tablename__ = "ene_hsrp_states"
    __table_args__ = (
        UniqueConstraint("session_id", "snapshot_revision", name="uq_ene_hsrp_session_rev"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_revision: Mapped[int] = mapped_column(Integer, nullable=False)

    groups_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    members_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    tracking_objects_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    events_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    fault_signatures_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ENENATState(Base):
    """Engine 8: Static NAT, Dynamic NAT, PAT Overload pools, translation table & hit statistics."""

    __tablename__ = "ene_nat_states"
    __table_args__ = (
        UniqueConstraint("session_id", name="uq_ene_nat_session"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    snapshot_revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    interface_roles_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    pools_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    rules_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    translations_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    statistics_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    events_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    fault_signatures_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
