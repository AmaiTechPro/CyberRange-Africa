from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain import Base


class ENEPacketTrace(Base):
    """Engine 9: Persisted end-to-end packet simulation trace with hops, overlays & CCNA learning notes."""

    __tablename__ = "ene_packet_traces"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    initiation_type: Mapped[str] = mapped_column(String(32), default="INTERACTIVE", nullable=False)
    trace_mode: Mapped[str] = mapped_column(String(16), default="CCNA", nullable=False)

    source_node: Mapped[str] = mapped_column(String(128), nullable=False)
    source_ip: Mapped[str] = mapped_column(String(64), nullable=False)
    destination_target: Mapped[str] = mapped_column(String(128), nullable=False)
    destination_ip: Mapped[str] = mapped_column(String(64), nullable=False)
    protocol: Mapped[str] = mapped_column(String(24), nullable=False)
    src_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    dst_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    verdict: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    final_result: Mapped[str] = mapped_column(Text, nullable=False)
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    hops_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    protocol_visualizations_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    topology_overlay_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    ccna_learning_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ENEPacketFlowState(Base):
    """Engine 9: Session-level Packet Flow aggregate counters, ARP table cache & latest topology overlay."""

    __tablename__ = "ene_packet_flow_states"
    __table_args__ = (
        UniqueConstraint("session_id", name="uq_ene_packet_flow_session"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    last_trace_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    total_traces: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    delivered_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dropped_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    active_overlay_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    arp_cache_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
