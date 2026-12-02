from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ==============================================================================
# Shared Packet-Flow Verdict & Troubleshooting Fault Contracts
# ==============================================================================

class FaultSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class ENEFaultSignature(BaseModel):
    engine: Literal["STP", "DHCP", "ACL"]
    fault_code: str
    severity: FaultSeverity
    node_name: str
    interface: Optional[str] = None
    vlan_id: Optional[int] = None
    summary: str
    root_cause: str
    remediation_hint: str
    ccna_objective: str


class PacketFlowVerdict(BaseModel):
    engine: Literal["STP", "DHCP", "ACL"]
    permitted: bool
    action: str
    reason: str
    matched_rule_or_state: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


# ==============================================================================
# Engine 3: STP Engine State & IOS Show Models
# ==============================================================================

class STPPortRole(str, Enum):
    ROOT = "Root"
    DESIGNATED = "Designated"
    ALTERNATE = "Alternate"
    BACKUP = "Backup"
    DISABLED = "Disabled"


class STPPortState(str, Enum):
    BLOCKING = "Blocking"
    LISTENING = "Listening"
    LEARNING = "Learning"
    FORWARDING = "Forwarding"
    DISABLED = "Disabled"
    ERR_DISABLED = "Err-Disabled"


class STPPortDetail(BaseModel):
    node_name: str
    interface: str
    vlan_id: int
    role: STPPortRole
    state: STPPortState
    cost: int
    priority: int = 128
    port_id: str
    portfast: bool = False
    bpdu_guard: bool = False
    link_type: str = "P2P"


class STPVlanSummary(BaseModel):
    vlan_id: int
    stp_mode: str
    root_bridge_node: str
    root_bridge_id: str
    root_priority: int
    root_cost: int
    is_local_root: bool
    ports: List[STPPortDetail] = Field(default_factory=list)


class ShowSpanningTreeResponse(BaseModel):
    session_id: UUID
    node_name: str
    stp_mode: str
    vlans: List[STPVlanSummary] = Field(default_factory=list)
    events: List[Dict[str, Any]] = Field(default_factory=list)


class ShowSpanningTreeRootResponse(BaseModel):
    session_id: UUID
    roots_by_vlan: Dict[int, Dict[str, Any]] = Field(default_factory=dict)


class STPTraversalQuery(BaseModel):
    node_name: str
    interface: str
    vlan_id: int = 1


class STPStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    snapshot_revision: int
    stp_mode: str
    vlan_topologies_json: Dict[str, Any]
    port_states_json: Dict[str, Any]
    root_bridges_json: Dict[str, Any]
    events_json: List[Dict[str, Any]]
    fault_signatures_json: List[Dict[str, Any]]
    converged: bool
    created_at: datetime


# ==============================================================================
# Engine 4: DHCP Engine State, DORA Simulation & IOS Show Models
# ==============================================================================

class DHCPDORAStep(BaseModel):
    step: Literal["DISCOVER", "OFFER", "REQUEST", "ACK", "NAK"]
    src_ip: str
    dst_ip: str
    src_mac: str
    via_relay: bool = False
    giaddr: Optional[str] = None
    offered_ip: Optional[str] = None
    gateway: Optional[str] = None
    dns_server: Optional[str] = None
    detail: str


class DHCPDORARequest(BaseModel):
    client_node: str
    client_mac: str
    ingress_switch_or_router: str
    ingress_interface: str
    vlan_id: int = 1
    lease_seconds: int = 86400


class DHCPDORAResponse(BaseModel):
    success: bool
    assigned_ip: Optional[str] = None
    subnet_mask: Optional[str] = None
    default_gateway: Optional[str] = None
    dns_server: Optional[str] = None
    pool_name: Optional[str] = None
    dora_trace: List[DHCPDORAStep] = Field(default_factory=list)
    verdict: PacketFlowVerdict


class DHCPBindingEntry(BaseModel):
    ip_address: str
    client_mac: str
    client_node: str
    pool_name: str
    lease_expires_at: str
    status: Literal["ACTIVE", "EXPIRED"] = "ACTIVE"


class ShowIPDHCPBindingResponse(BaseModel):
    session_id: UUID
    bindings: List[DHCPBindingEntry] = Field(default_factory=list)


class ShowIPDHCPPoolResponse(BaseModel):
    session_id: UUID
    pools: Dict[str, Dict[str, Any]] = Field(default_factory=dict)


class ShowIPDHCPServerStatsResponse(BaseModel):
    session_id: UUID
    statistics: Dict[str, Any] = Field(default_factory=dict)


class DHCPStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    snapshot_revision: int
    pools_json: Dict[str, Any]
    excluded_ranges_json: List[Dict[str, Any]]
    bindings_json: List[Dict[str, Any]]
    relay_agents_json: Dict[str, Any]
    statistics_json: Dict[str, Any]
    fault_signatures_json: List[Dict[str, Any]]
    updated_at: datetime


# ==============================================================================
# Engine 5: ACL Engine State, Packet Evaluation & IOS Show Models
# ==============================================================================

class ACLPacketEvalRequest(BaseModel):
    node_name: str
    acl_name: Optional[str] = None
    interface: Optional[str] = None
    direction: Optional[Literal["in", "out"]] = None
    protocol: str = "ip"
    src_ip: str
    dst_ip: str
    src_port: Optional[int] = None
    dst_port: Optional[int] = None
    tcp_established: bool = False
    increment_counters: bool = True


class ACLPacketEvalResponse(BaseModel):
    node_name: str
    acl_name: Optional[str] = None
    verdict: PacketFlowVerdict
    evaluated_entries: List[Dict[str, Any]] = Field(default_factory=list)


class ShowAccessListsResponse(BaseModel):
    session_id: UUID
    node_name: str
    access_lists: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)


class ACLStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    snapshot_revision: int
    node_acls_json: Dict[str, Any]
    interface_bindings_json: Dict[str, Any]
    hit_counters_json: Dict[str, Any]
    fault_signatures_json: List[Dict[str, Any]]
    updated_at: datetime


# ==============================================================================
# Unified Phase B Execution & Diagnostics Envelope
# ==============================================================================

class PhaseBPipelineResponse(BaseModel):
    session_id: UUID
    snapshot_revision: int
    stp: STPStateResponse
    dhcp: DHCPStateResponse
    acl: ACLStateResponse
    all_fault_signatures: List[ENEFaultSignature] = Field(default_factory=list)
