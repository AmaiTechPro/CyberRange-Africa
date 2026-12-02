from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ==============================================================================
# Engine 0: Configuration Registry Schemas
# ==============================================================================

class ParsedIOSConfig(BaseModel):
    hostname: str = "Router"
    ip_routing: bool = True
    interfaces: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    vlans: Dict[int, Dict[str, Any]] = Field(default_factory=dict)
    static_routes: List[Dict[str, Any]] = Field(default_factory=list)
    ospf: Dict[str, Any] = Field(default_factory=dict)
    eigrp: Dict[str, Any] = Field(default_factory=dict)
    bgp: Dict[str, Any] = Field(default_factory=dict)
    hsrp: Dict[str, Any] = Field(default_factory=dict)
    dhcp_pools: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    dhcp_excluded: List[str] = Field(default_factory=list)
    nat_rules: List[Dict[str, Any]] = Field(default_factory=list)
    acls: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)
    route_maps: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)
    prefix_lists: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)
    object_groups: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    raw_unparsed_lines: List[str] = Field(default_factory=list)


class ConfigInitializeNodeRequest(BaseModel):
    node_name: str = Field(..., min_length=1, max_length=128)
    device_role: str = Field(default="router", max_length=64)
    startup_config_text: str = Field(default="")


class ConfigApplyCommandRequest(BaseModel):
    commands: List[str] = Field(..., min_length=1)
    cli_mode: str = Field(default="config", max_length=64)
    actor: str = Field(default="student", max_length=128)


class ConfigCommitRequest(BaseModel):
    """Equivalent to `copy running-config startup-config` or `write memory`."""
    actor: str = Field(default="student", max_length=128)
    label: str = Field(default="write memory", max_length=128)


class ConfigRollbackRequest(BaseModel):
    target_revision: int = Field(..., ge=1)
    actor: str = Field(default="student", max_length=128)


class ConfigReloadRequest(BaseModel):
    """Equivalent to IOS `reload`: discards unsaved running-config and restores startup-config."""
    actor: str = Field(default="student", max_length=128)


class ConfigRevisionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    revision_number: int
    target_store: str
    action_label: str
    config_hash: str
    created_by: str
    created_at: datetime


class CommandHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sequence_num: int
    cli_mode: str
    command_text: str
    accepted: bool
    error_message: Optional[str] = None
    actor: str
    executed_at: datetime


class ConfigRegistryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    node_name: str
    device_role: str
    running_config_text: str
    startup_config_text: str
    parsed_running_json: Dict[str, Any]
    parsed_startup_json: Dict[str, Any]
    running_hash: str
    startup_hash: str
    is_dirty: bool
    current_revision: int
    updated_at: datetime


# ==============================================================================
# Engine 1: Network State Engine Schemas
# ==============================================================================

class DeviceRuntimeInput(BaseModel):
    node_name: str
    device_role: str = "router"
    interfaces: Dict[str, Any] = Field(default_factory=dict)
    rib: List[Dict[str, Any]] = Field(default_factory=list)
    fib: List[Dict[str, Any]] = Field(default_factory=list)
    arp_table: Dict[str, str] = Field(default_factory=dict)
    mac_table: List[Dict[str, Any]] = Field(default_factory=list)
    protocol_runtime: Dict[str, Any] = Field(default_factory=dict)


class ReconcileNetworkStateRequest(BaseModel):
    trigger_source: str = Field(default="cli_commit")
    runtime_devices: List[DeviceRuntimeInput] = Field(default_factory=list)


class DeviceStateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    node_name: str
    device_role: str
    config_running_hash: str
    interfaces_json: Dict[str, Any]
    rib_json: List[Dict[str, Any]]
    fib_json: List[Dict[str, Any]]
    arp_table_json: Dict[str, str]
    mac_table_json: List[Dict[str, Any]]
    protocol_runtime_json: Dict[str, Any]


class NetworkSnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    revision: int
    trigger_source: str
    convergence_status: str
    global_rib_json: List[Dict[str, Any]]
    state_checksum: str
    created_at: datetime
    devices: List[DeviceStateResponse] = Field(default_factory=list)


# ==============================================================================
# Engine 2: Topology Engine Schemas
# ==============================================================================

class TopologyLinkInput(BaseModel):
    link_id: str
    src_node: str
    src_if: str
    dst_node: str
    dst_if: str
    admin_up: bool = True
    l2_attributes: Dict[str, Any] = Field(default_factory=dict)
    l3_attributes: Dict[str, Any] = Field(default_factory=dict)


class TopologyBuildRequest(BaseModel):
    links: List[TopologyLinkInput] = Field(default_factory=list)


class TopologyLinkToggleRequest(BaseModel):
    admin_up: bool


class TopologyLinkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    link_id: str
    src_node: str
    src_if: str
    dst_node: str
    dst_if: str
    admin_up: bool
    oper_up: bool
    l2_attributes_json: Dict[str, Any]
    l3_attributes_json: Dict[str, Any]


class TopologyGraphResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    session_id: UUID
    snapshot_revision: int
    adjacency_json: Dict[str, Any]
    broadcast_domains_json: Dict[str, Any]
    l3_subnets_json: Dict[str, Any]
    updated_at: datetime
    links: List[TopologyLinkResponse] = Field(default_factory=list)


class ENEPipelineExecutionResponse(BaseModel):
    session_id: UUID
    trigger: str
    config_registry: Optional[ConfigRegistryResponse] = None
    snapshot: NetworkSnapshotResponse
    topology: TopologyGraphResponse
