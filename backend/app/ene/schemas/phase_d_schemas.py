from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ==============================================================================
# Core Enums: Initiation, Trace Modes, Protocols, Overlay Colors & Verdicts
# ==============================================================================

class TraceInitiationType(str, Enum):
    INTERACTIVE = "INTERACTIVE"
    MANUAL = "MANUAL"
    LAB_VERIFICATION = "LAB_VERIFICATION"
    API_DRIVEN = "API_DRIVEN"


class TraceDetailMode(str, Enum):
    BASIC = "BASIC"
    CCNA = "CCNA"
    EXPERT = "EXPERT"


class SupportedPacketProtocol(str, Enum):
    ICMP = "ICMP"
    ARP = "ARP"
    IPV4 = "IPV4"
    IPV6 = "IPV6"
    TCP = "TCP"
    UDP = "UDP"
    DHCP = "DHCP"
    DNS = "DNS"
    HTTP = "HTTP"
    HTTPS = "HTTPS"
    SSH = "SSH"
    OSPF_HELLO = "OSPF_HELLO"
    HSRP_HELLO = "HSRP_HELLO"
    BGP_MESSAGE = "BGP_MESSAGE"


class PacketFinalVerdict(str, Enum):
    DELIVERED = "DELIVERED"
    DROPPED_ACL = "DROPPED_ACL"
    DROPPED_NO_ROUTE = "DROPPED_NO_ROUTE"
    DROPPED_STP = "DROPPED_STP"
    DROPPED_HSRP = "DROPPED_HSRP"
    DROPPED_NAT = "DROPPED_NAT"
    FAILED_ARP = "FAILED_ARP"
    FAILED_DHCP = "FAILED_DHCP"
    TTL_EXPIRED = "TTL_EXPIRED"
    UNKNOWN = "UNKNOWN"


class OverlayColor(str, Enum):
    GREEN = "GREEN"     # Forwarded
    RED = "RED"         # Dropped
    YELLOW = "YELLOW"   # Waiting / ARP / DHCP Discovery
    BLUE = "BLUE"       # NAT Translated
    PURPLE = "PURPLE"   # HSRP Active Gateway Resolution
    ORANGE = "ORANGE"   # ACL Evaluated


# ==============================================================================
# Per-Hop Model & Topology Overlay Models
# ==============================================================================

class PacketTraceHop(BaseModel):
    hop_number: int
    device: str
    device_role: str
    ingress_interface: Optional[str] = None
    egress_interface: Optional[str] = None
    vlan: Optional[int] = None
    mac_address: str
    source_ip: str
    destination_ip: str
    src_port: Optional[int] = None
    dst_port: Optional[int] = None
    ttl: int

    # Sub-engine decisions
    routing_decision: str
    nat_decision: str
    acl_decision: str
    stp_decision: str
    hsrp_decision: str
    final_forwarding_action: Literal["FORWARDED", "DELIVERED", "DROPPED", "CONSUMED_CONTROL_PLANE"]

    # Educational & visual annotations
    overlay_color: OverlayColor
    explanation: str
    expert_details: Dict[str, Any] = Field(default_factory=dict)


class TopologyLinkOverlay(BaseModel):
    link_id: Optional[str] = None
    src_node: str
    src_if: Optional[str] = None
    dst_node: str
    dst_if: Optional[str] = None
    color: OverlayColor
    label: str
    animated: bool = True


class TopologyNodeOverlay(BaseModel):
    node_name: str
    color: OverlayColor
    badge: str
    status: Literal["TRANSIT", "SOURCE", "DESTINATION", "DROPPED_HERE", "NAT_BOUNDARY", "HSRP_ACTIVE"]


class TopologyOverlayBundle(BaseModel):
    nodes: List[TopologyNodeOverlay] = Field(default_factory=list)
    links: List[TopologyLinkOverlay] = Field(default_factory=list)
    legend: Dict[str, str] = Field(
        default_factory=lambda: {
            "GREEN": "Forwarded",
            "RED": "Dropped",
            "YELLOW": "Waiting (ARP/DHCP)",
            "BLUE": "NAT Translated",
            "PURPLE": "HSRP Gateway",
            "ORANGE": "ACL Evaluated",
        }
    )


# ==============================================================================
# Protocol-Specific Visualization Panels (ARP, DHCP, OSPF, HSRP, NAT, ACL, STP)
# ==============================================================================

class ARPVisualizationPanel(BaseModel):
    triggered: bool = False
    target_ip: Optional[str] = None
    resolved_mac: Optional[str] = None
    cache_hit: bool = False
    steps: List[Dict[str, str]] = Field(default_factory=list)


class ProtocolVisualizationsBundle(BaseModel):
    arp: ARPVisualizationPanel = Field(default_factory=ARPVisualizationPanel)
    dhcp: Dict[str, Any] = Field(default_factory=dict)
    stp: Dict[str, Any] = Field(default_factory=dict)
    acl: Dict[str, Any] = Field(default_factory=dict)
    ospf: Dict[str, Any] = Field(default_factory=dict)
    hsrp: Dict[str, Any] = Field(default_factory=dict)
    nat: Dict[str, Any] = Field(default_factory=dict)


# ==============================================================================
# CCNA Learning Mode & Boson/NetAcad Explanation Output
# ==============================================================================

class CCNALearningSummary(BaseModel):
    what_happened: str
    why_it_happened: str
    related_ccna_objective: str
    related_cisco_commands: List[str] = Field(default_factory=list)
    common_exam_mistakes: List[str] = Field(default_factory=list)
    troubleshooting_tips: List[str] = Field(default_factory=list)
    step_by_step_notes: List[str] = Field(default_factory=list)


# ==============================================================================
# Packet Trace Request, Response & Grading Verification Contracts
# ==============================================================================

class PacketTraceRequest(BaseModel):
    session_id: UUID
    user_id: Optional[str] = None
    initiation_type: TraceInitiationType = TraceInitiationType.INTERACTIVE
    trace_mode: TraceDetailMode = TraceDetailMode.CCNA

    source_node: str
    source_ip: Optional[str] = None
    source_mac: Optional[str] = None
    source_vlan: int = 1
    gateway_ip: Optional[str] = None

    destination_target: str  # Node name (e.g., "WEB-SRV") or IP (e.g., "8.8.8.8")
    destination_ip: Optional[str] = None
    protocol: SupportedPacketProtocol = SupportedPacketProtocol.ICMP
    src_port: Optional[int] = None
    dst_port: Optional[int] = None
    initial_ttl: int = 64
    tcp_established: bool = False


class PacketTraceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    trace_id: UUID
    session_id: UUID
    user_id: Optional[str] = None
    initiation_type: TraceInitiationType
    trace_mode: TraceDetailMode

    source_node: str
    source_ip: str
    destination_target: str
    destination_ip: str
    protocol: SupportedPacketProtocol
    src_port: Optional[int] = None
    dst_port: Optional[int] = None

    verdict: PacketFinalVerdict
    final_result: str
    duration_ms: float

    hops: List[PacketTraceHop] = Field(default_factory=list)
    protocol_visualizations: ProtocolVisualizationsBundle
    topology_overlay: TopologyOverlayBundle
    ccna_learning: CCNALearningSummary
    created_at: datetime


class PacketExplainRequest(BaseModel):
    trace_id: UUID
    trace_mode: TraceDetailMode = TraceDetailMode.CCNA


class PacketExplainResponse(BaseModel):
    trace_id: UUID
    trace_mode: TraceDetailMode
    verdict: PacketFinalVerdict
    ccna_learning: CCNALearningSummary
    hop_explanations: List[Dict[str, Any]] = Field(default_factory=list)


class PacketGradingAssertion(BaseModel):
    name: str
    expected_verdict: PacketFinalVerdict = PacketFinalVerdict.DELIVERED
    require_nat: Optional[bool] = None
    expected_after_nat_ip: Optional[str] = None
    expected_hsrp_gateway: Optional[str] = None
    expected_ospf_next_hop: Optional[str] = None
    expected_drop_node: Optional[str] = None
    trace_request: PacketTraceRequest


class PacketVerificationRequest(BaseModel):
    session_id: UUID
    assertions: List[PacketGradingAssertion] = Field(default_factory=list)


class PacketAssertionResult(BaseModel):
    name: str
    passed: bool
    actual_verdict: PacketFinalVerdict
    expected_verdict: PacketFinalVerdict
    trace_id: UUID
    details: str


class PacketVerificationResponse(BaseModel):
    session_id: UUID
    all_passed: bool
    score_pct: float
    passed_count: int
    total_count: int
    results: List[PacketAssertionResult] = Field(default_factory=list)


class PacketFlowStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    last_trace_id: Optional[UUID] = None
    total_traces: int
    delivered_count: int
    dropped_count: int
    active_overlay_json: Dict[str, Any]
    arp_cache_json: Dict[str, Any]
    updated_at: datetime
