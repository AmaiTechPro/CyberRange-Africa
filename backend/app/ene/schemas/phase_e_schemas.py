from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ==============================================================================
# Core Enums: Domains, Modes, Difficulties, Technologies & 33-Fault Catalog
# ==============================================================================

class CCNADomain(str, Enum):
    NETWORK_FUNDAMENTALS = "Network Fundamentals"
    NETWORK_ACCESS = "Network Access"
    IP_CONNECTIVITY = "IP Connectivity"
    IP_SERVICES = "IP Services"
    SECURITY_FUNDAMENTALS = "Security Fundamentals"
    AUTOMATION = "Automation"


class TroubleshootingTechnology(str, Enum):
    LAYER1 = "LAYER1"
    STP = "STP"
    DHCP = "DHCP"
    ACL = "ACL"
    OSPF = "OSPF"
    HSRP = "HSRP"
    NAT = "NAT"


class ScenarioMode(str, Enum):
    GUIDED = "GUIDED"
    EXAM = "EXAM"


class ScenarioDifficulty(str, Enum):
    FOUNDATION = "FOUNDATION"
    ASSOCIATE = "ASSOCIATE"
    BOSON_HARD = "BOSON_HARD"


class SkillRating(str, Enum):
    APPRENTICE = "APPRENTICE"
    TECHNICIAN = "TECHNICIAN"
    ASSOCIATE_ENGINEER = "ASSOCIATE_ENGINEER"
    SENIOR_ENGINEER = "SENIOR_ENGINEER"
    CCNA_MASTER = "CCNA_MASTER"


class FaultCatalogCode(str, Enum):
    # Layer 1 Faults
    L1_INTERFACE_SHUTDOWN = "L1_INTERFACE_SHUTDOWN"
    L1_CABLE_DISCONNECT = "L1_CABLE_DISCONNECT"
    L1_WRONG_SPEED = "L1_WRONG_SPEED"
    L1_WRONG_DUPLEX = "L1_WRONG_DUPLEX"

    # Layer 2 Faults
    L2_WRONG_VLAN = "L2_WRONG_VLAN"
    L2_MISSING_VLAN = "L2_MISSING_VLAN"
    L2_WRONG_TRUNK = "L2_WRONG_TRUNK"
    L2_WRONG_NATIVE_VLAN = "L2_WRONG_NATIVE_VLAN"
    L2_STP_ROOT_ISSUE = "L2_STP_ROOT_ISSUE"
    L2_ETHERCHANNEL_MISMATCH = "L2_ETHERCHANNEL_MISMATCH"
    L2_BPDU_GUARD_VIOLATION = "L2_BPDU_GUARD_VIOLATION"

    # DHCP Faults
    DHCP_WRONG_POOL = "DHCP_WRONG_POOL"
    DHCP_WRONG_GATEWAY = "DHCP_WRONG_GATEWAY"
    DHCP_WRONG_EXCLUDED_RANGE = "DHCP_WRONG_EXCLUDED_RANGE"
    DHCP_POOL_EXHAUSTION = "DHCP_POOL_EXHAUSTION"
    DHCP_WRONG_HELPER_ADDRESS = "DHCP_WRONG_HELPER_ADDRESS"

    # ACL Faults
    ACL_WRONG_DIRECTION = "ACL_WRONG_DIRECTION"
    ACL_WRONG_WILDCARD_MASK = "ACL_WRONG_WILDCARD_MASK"
    ACL_MISSING_PERMIT = "ACL_MISSING_PERMIT"
    ACL_MISSING_DENY = "ACL_MISSING_DENY"
    ACL_IMPLICIT_DENY = "ACL_IMPLICIT_DENY"

    # OSPF Faults
    OSPF_AREA_MISMATCH = "OSPF_AREA_MISMATCH"
    OSPF_ROUTER_ID_DUPLICATE = "OSPF_ROUTER_ID_DUPLICATE"
    OSPF_HELLO_MISMATCH = "OSPF_HELLO_MISMATCH"
    OSPF_DEAD_TIMER_MISMATCH = "OSPF_DEAD_TIMER_MISMATCH"
    OSPF_NETWORK_STATEMENT_MISSING = "OSPF_NETWORK_STATEMENT_MISSING"
    OSPF_PASSIVE_INTERFACE_ERROR = "OSPF_PASSIVE_INTERFACE_ERROR"
    OSPF_MTU_MISMATCH = "OSPF_MTU_MISMATCH"

    # HSRP Faults
    HSRP_WRONG_VIP = "HSRP_WRONG_VIP"
    HSRP_WRONG_PRIORITY = "HSRP_WRONG_PRIORITY"
    HSRP_MISSING_PREEMPT = "HSRP_MISSING_PREEMPT"
    HSRP_INTERFACE_TRACKING_FAILURE = "HSRP_INTERFACE_TRACKING_FAILURE"
    HSRP_SPLIT_BRAIN = "HSRP_SPLIT_BRAIN"

    # NAT Faults
    NAT_MISSING_INSIDE_INTERFACE = "NAT_MISSING_INSIDE_INTERFACE"
    NAT_MISSING_OUTSIDE_INTERFACE = "NAT_MISSING_OUTSIDE_INTERFACE"
    NAT_WRONG_ACL = "NAT_WRONG_ACL"
    NAT_WRONG_POOL = "NAT_WRONG_POOL"
    NAT_MISSING_OVERLOAD = "NAT_MISSING_OVERLOAD"


# ==============================================================================
# Fault Injection, Root Cause Correlation & Progressive Hint Models
# ==============================================================================

class InjectedFaultRecord(BaseModel):
    fault_id: UUID
    fault_type: FaultCatalogCode
    technology: TroubleshootingTechnology
    ccna_domain: CCNADomain
    ccna_objective: str
    affected_devices: List[str] = Field(default_factory=list)
    affected_interface: Optional[str] = None
    injected_commands: List[str] = Field(default_factory=list)
    expected_symptoms: List[str] = Field(default_factory=list)
    expected_investigation: List[str] = Field(default_factory=list)
    expected_fixes: List[str] = Field(default_factory=list)
    expected_verification: List[str] = Field(default_factory=list)


class RootCauseCorrelationReport(BaseModel):
    session_id: UUID
    root_cause: str
    primary_fault_type: Optional[str] = None
    affected_devices: List[str] = Field(default_factory=list)
    contributing_causes: List[str] = Field(default_factory=list)
    symptoms: List[str] = Field(default_factory=list)
    protocol_impact: Dict[str, Any] = Field(default_factory=dict)
    correlated_faults: List[Dict[str, Any]] = Field(default_factory=list)


class ProgressiveHint(BaseModel):
    level: Literal[1, 2, 3, 4, 5]
    title: str
    content: str


class BosonStyleExplanation(BaseModel):
    problem_summary: str
    root_cause: str
    why_root_cause_broke_network: str
    correct_solution: List[str] = Field(default_factory=list)
    verification_steps: List[str] = Field(default_factory=list)
    why_alternative_fixes_fail: List[str] = Field(default_factory=list)
    cisco_exam_tips: List[str] = Field(default_factory=list)
    related_objectives: List[str] = Field(default_factory=list)


# ==============================================================================
# Scenario Generation, Injection & Student Evaluation Contracts
# ==============================================================================

class FaultInjectionRequest(BaseModel):
    session_id: UUID
    injection_mode: Literal["RANDOM", "OBJECTIVE", "SPECIFIC", "MULTI_FAULT"] = "OBJECTIVE"
    fault_types: List[FaultCatalogCode] = Field(default_factory=list)
    technology: Optional[TroubleshootingTechnology] = None
    ccna_domain: Optional[CCNADomain] = None
    fault_count: int = Field(default=1, ge=1, le=5)
    target_node: Optional[str] = None
    target_interface: Optional[str] = None


class ScenarioGenerateRequest(BaseModel):
    session_id: UUID
    mode: ScenarioMode = ScenarioMode.GUIDED
    difficulty: ScenarioDifficulty = ScenarioDifficulty.ASSOCIATE
    technology: Optional[TroubleshootingTechnology] = None
    ccna_domain: Optional[CCNADomain] = None
    fault_types: List[FaultCatalogCode] = Field(default_factory=list)
    fault_count: int = Field(default=1, ge=1, le=4)
    start_healthy: bool = False


class TroubleshootingScenarioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    title: str
    mode: ScenarioMode
    difficulty: ScenarioDifficulty
    ccna_domain: CCNADomain
    ccna_objective: str
    status: str
    expected_symptoms: List[str] = Field(default_factory=list)
    injected_faults: List[InjectedFaultRecord] = Field(default_factory=list)
    progressive_hints: List[ProgressiveHint] = Field(default_factory=list)
    boson_explanation: Optional[BosonStyleExplanation] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None


class VerificationCheckDetail(BaseModel):
    subsystem: Literal["INTERFACES", "ROUTES", "NEIGHBORS", "ACLS", "TRANSLATIONS", "GATEWAY_STATUS", "PACKET_FLOW", "OBJECTIVES"]
    passed: bool
    detail: str


class ResolutionVerificationResponse(BaseModel):
    session_id: UUID
    scenario_id: Optional[UUID] = None
    resolved: bool
    passed_checks: int
    total_checks: int
    checks: List[VerificationCheckDetail] = Field(default_factory=list)
    remaining_faults: List[Dict[str, Any]] = Field(default_factory=list)


class StudentEvaluationRequest(BaseModel):
    scenario_id: UUID
    student_id: str
    resolution_seconds: float = Field(default=120.0, ge=0.0)
    hints_used: int = Field(default=0, ge=0, le=5)
    commands_used: List[str] = Field(default_factory=list)
    verifications_performed: List[str] = Field(default_factory=list)
    identified_root_cause: Optional[str] = None


class StudentEvaluationResponse(BaseModel):
    attempt_id: UUID
    scenario_id: UUID
    student_id: str
    mode: ScenarioMode
    passed: bool
    score_pct: float
    xp_awarded: int
    skill_rating: SkillRating
    verification: ResolutionVerificationResponse
    boson_review: BosonStyleExplanation


class StudentReadinessResponse(BaseModel):
    student_id: str
    total_xp: int
    skill_rating: SkillRating
    scenarios_completed: int
    avg_resolution_seconds: float
    overall_readiness_pct: float
    ospf_readiness: float
    acl_readiness: float
    dhcp_readiness: float
    stp_readiness: float
    hsrp_readiness: float
    nat_readiness: float
    weak_areas: List[str] = Field(default_factory=list)
    most_common_errors: Dict[str, int] = Field(default_factory=dict)
