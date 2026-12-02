from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.domain import Base


class ENETroubleshootingScenario(Base):
    """Engine 10: Generated/Injected CCNA Troubleshooting Scenario with fault blueprint & Boson review."""

    __tablename__ = "ene_ts_scenarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), default="GUIDED", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(16), default="ASSOCIATE", nullable=False)
    ccna_domain: Mapped[str] = mapped_column(String(64), nullable=False)
    ccna_objective: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="ACTIVE", nullable=False)

    injected_faults_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    expected_symptoms_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    expected_investigation_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    expected_fixes_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    expected_verification_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    progressive_hints_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    boson_explanation_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class ENETroubleshootingAttempt(Base):
    """Engine 10: Student troubleshooting submission, verification checks, XP & skill rating."""

    __tablename__ = "ene_ts_attempts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ene_ts_scenarios.id", ondelete="CASCADE"), index=True, nullable=False
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("lab_sessions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    student_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    hints_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    resolution_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    commands_used_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    verifications_performed_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    verification_results_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)

    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    score_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skill_rating: Mapped[str] = mapped_column(String(32), default="APPRENTICE", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class ENEStudentReadiness(Base):
    """Engine 10: Longitudinal CCNA readiness analytics across OSPF, ACL, DHCP, STP, HSRP & NAT."""

    __tablename__ = "ene_ts_readiness"
    __table_args__ = (
        UniqueConstraint("student_id", name="uq_ene_ts_readiness_student"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    total_xp: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    skill_rating: Mapped[str] = mapped_column(String(32), default="APPRENTICE", nullable=False)
    scenarios_completed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    avg_resolution_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    overall_readiness_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    technology_scores_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    error_frequency_json: Mapped[Dict[str, int]] = mapped_column(JSONB, default=dict, nullable=False)
    weak_areas_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
