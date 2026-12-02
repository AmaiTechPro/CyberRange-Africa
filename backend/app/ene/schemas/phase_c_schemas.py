from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.ene.schemas.phase_b_schemas import FaultSeverity, PacketFlowVerdict


# ==============================================================================
# Shared Phase C Fault Signature & Verification Schemas
# ==============================================================================

class PhaseCFaultSignature(BaseModel):
    engine: Literal["OSPF", "HSRP", "NAT"]
    fault_code: str
    severity: FaultSeverity
    node_name: str
    interface: Optional[str] = None
    group_or_area: Optional[str] = None
    summary: str
    root_cause: str
    remediation_hint: str
    ccna_objective: str


class EngineVerificationAssertion(BaseModel):
    assertion: str
    passed: bool
    actual_value: Any
    expected_value: Any


class EngineVerificationReport(BaseModel):
    session_id: UUID
    engine: Literal["OSPF", "HSRP", "NAT"]
    healthy: bool
    passed_count: int
    total_count: int
    assertions: List[EngineVerificationAssertion] = Field(default_factory=list)


class EngineDiagnosticsReport(BaseModel):
    session_id: UUID
    engine: Literal["OSPF", "HSRP", "NAT"]
    status: Literal["HEALTHY", "DEGRADED", "CRITICAL"]
    fault_count: int
    faults: List[PhaseCFaultSignature] = Field(default_factory=list)
    events: List[Dict[str, Any]] = Field(default_factory=list)


# ==============================================================================
# Engine 6: OSPF Engine Models & IOS Show Schemas
# ==============================================================================

class OSPFNeighborFSMState(str, Enum):
    DOWN = "Down"
    INIT = "Init"
    TWO_WAY = "2-Way"
    EXSTART = "ExStart"
    EXCHANGE = "Exchange"
    LOADING = "Loading"
    FULL = "Full"


class OSPFNeighborEntry(BaseModel):
    local_node: str
    local_interface: str
    neighbor_node: str
    neighbor_router_id: str
    neighbor_ip: str
    area: str = "0"
    state: OSPFNeighborFSMState
    dr_role: Literal["DR", "BDR", "DROTHER", "P2P"] = "P2P"
    priority: int = 1
    hello_interval: int = 10
    dead_interval: int = 40
    stall_reason: Optional[str] = None


class OSPFRouteResolutionRequest(BaseModel):
    node_name: str
    destination_ip: str


class OSPFRouteResolutionResponse(BaseModel):
    node_name: str
    destination_ip: str
    resolved: bool
    selected_route: Optional[str] = None
    route_type: Optional[str] = None  # O | O*E2
    metric: Optional[int] = None
    outgoing_interface: Optional[str] = None
    next_hop: Optional[str] = None
    verdict: PacketFlowVerdict


class ShowIPOSPFNeighborResponse(BaseModel):
    session_id: UUID
    node_name: Optional[str] = None
    neighbors: List[OSPFNeighborEntry] = Field(default_factory=list)


class ShowIPOSPFInterfaceResponse(BaseModel):
    session_id: UUID
    node_name: Optional[str] = None
    interfaces: List[Dict[str, Any]] = Field(default_factory=list)


class ShowIPOSPFDatabaseResponse(BaseModel):
    session_id: UUID
    lsdb: Dict[str, Any] = Field(default_factory=dict)


class ShowIPRouteOSPFResponse(BaseModel):
    session_id: UUID
    node_name: Optional[str] = None
    routes: List[Dict[str, Any]] = Field(default_factory=list)


class OSPFStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    snapshot_revision: int
    processes_json: Dict[str, Any]
    interfaces_json: Dict[str, Any]
    neighbors_json: List[Dict[str, Any]]
    lsdb_json: Dict[str, Any]
    spf_routes_json: List[Dict[str, Any]]
    spf_runs: int
    events_json: List[Dict[str, Any]]
    fault_signatures_json: List[Dict[str, Any]]
    converged: bool
    created_at: datetime


# ==============================================================================
# Engine 7: HSRP Engine Models & IOS Show Schemas
# ==============================================================================

class HSRPFSMState(str, Enum):
    INITIAL = "Initial"
    LEARN = "Learn"
    LISTEN = "Listen"
    SPEAK = "Speak"
    STANDBY = "Standby"
    ACTIVE = "Active"


class HSRPMemberEntry(BaseModel):
    node_name: str
    interface: str
    vlan_id: Optional[int] = None
    group_id: int
    version: int = 1
    virtual_ip: Optional[str] = None
    virtual_mac: str
    configured_priority: int = 100
    effective_priority: int = 100
    preempt: bool = False
    state: HSRPFSMState
    active_router: Optional[str] = None
    standby_router: Optional[str] = None
    tracked_objects: List[Dict[str, Any]] = Field(default_factory=list)


class HSRPGatewayResolutionRequest(BaseModel):
    host_ip: str
    gateway_vip: str
    vlan_id: Optional[int] = None


class HSRPGatewayResolutionResponse(BaseModel):
    host_ip: str
    gateway_vip: str
    resolved: bool
    group_id: Optional[int] = None
    resolved_active_gateway: Optional[str] = None
    active_interface: Optional[str] = None
    standby_gateway: Optional[str] = None
    virtual_mac: Optional[str] = None
    verdict: PacketFlowVerdict


class ShowStandbyResponse(BaseModel):
    session_id: UUID
    node_name: Optional[str] = None
    members: List[HSRPMemberEntry] = Field(default_factory=list)


class ShowStandbyBriefResponse(BaseModel):
    session_id: UUID
    brief: List[Dict[str, Any]] = Field(default_factory=list)


class HSRPStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    snapshot_revision: int
    groups_json: Dict[str, Any]
    members_json: List[Dict[str, Any]]
    tracking_objects_json: Dict[str, Any]
    events_json: List[Dict[str, Any]]
    fault_signatures_json: List[Dict[str, Any]]
    created_at: datetime


# ==============================================================================
# Engine 8: NAT Engine Models & IOS Show Schemas
# ==============================================================================

class NATDirection(str, Enum):
    INSIDE_TO_OUTSIDE = "inside_to_outside"
    OUTSIDE_TO_INSIDE = "outside_to_inside"


class NATTranslationRequest(BaseModel):
    node_name: str
    ingress_interface: str
    egress_interface: str
    protocol: str = "tcp"
    src_ip: str
    src_port: int = 5000
    dst_ip: str
    dst_port: int = 443


class NATTranslationResponse(BaseModel):
    translated: bool
    nat_type: Optional[Literal["STATIC", "DYNAMIC", "PAT_OVERLOAD", "UNTRANSLATE"]] = None
    before_nat: str
    after_nat: str
    inside_local: Optional[str] = None
    inside_global: Optional[str] = None
    outside_local: Optional[str] = None
    outside_global: Optional[str] = None
    verdict: PacketFlowVerdict


class ShowIPNATTranslationsResponse(BaseModel):
    session_id: UUID
    node_name: Optional[str] = None
    translations: List[Dict[str, Any]] = Field(default_factory=list)


class ShowIPNATStatisticsResponse(BaseModel):
    session_id: UUID
    statistics: Dict[str, Any] = Field(default_factory=dict)


class ShowIPNATPoolResponse(BaseModel):
    session_id: UUID
    pools: Dict[str, Any] = Field(default_factory=dict)


class NATStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    snapshot_revision: int
    interface_roles_json: Dict[str, Any]
    pools_json: Dict[str, Any]
    rules_json: List[Dict[str, Any]]
    translations_json: List[Dict[str, Any]]
    statistics_json: Dict[str, Any]
    events_json: List[Dict[str, Any]]
    fault_signatures_json: List[Dict[str, Any]]
    updated_at: datetime


# ==============================================================================
# Unified Phase C Pipeline Response
# ==============================================================================

class PhaseCPipelineResponse(BaseModel):
    session_id: UUID
    snapshot_revision: int
    ospf: OSPFStateResponse
    hsrp: HSRPStateResponse
    nat: NATStateResponse
    all_fault_signatures: List[PhaseCFaultSignature] = Field(default_factory=list)
