from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ENEWSMessageType(str, Enum):
    # Inbound Client -> Server
    SUBSCRIBE_SESSION = "SUBSCRIBE_SESSION"
    REQUEST_STATE_SYNC = "REQUEST_STATE_SYNC"
    APPLY_CLI_COMMANDS = "APPLY_CLI_COMMANDS"
    TOGGLE_LINK = "TOGGLE_LINK"
    SIMULATE_DHCP_DORA = "SIMULATE_DHCP_DORA"
    EVALUATE_ACL_PACKET = "EVALUATE_ACL_PACKET"
    RESOLVE_OSPF_ROUTE = "RESOLVE_OSPF_ROUTE"
    RESOLVE_HSRP_GATEWAY = "RESOLVE_HSRP_GATEWAY"
    TRANSLATE_NAT_PACKET = "TRANSLATE_NAT_PACKET"
    RUN_PACKET_TRACE = "RUN_PACKET_TRACE"
    REQUEST_TS_HINT = "REQUEST_TS_HINT"
    VERIFY_TS_RESOLUTION = "VERIFY_TS_RESOLUTION"

    # Outbound Server -> Client
    STATE_SYNC_PAYLOAD = "STATE_SYNC_PAYLOAD"
    CONFIG_UPDATED = "CONFIG_UPDATED"
    SNAPSHOT_UPDATED = "SNAPSHOT_UPDATED"
    TOPOLOGY_UPDATED = "TOPOLOGY_UPDATED"
    STP_UPDATED = "STP_UPDATED"
    DHCP_UPDATED = "DHCP_UPDATED"
    ACL_UPDATED = "ACL_UPDATED"
    OSPF_UPDATED = "OSPF_UPDATED"
    HSRP_UPDATED = "HSRP_UPDATED"
    NAT_UPDATED = "NAT_UPDATED"
    PACKET_TRACE_RESULT = "PACKET_TRACE_RESULT"
    TS_SCENARIO_UPDATED = "TS_SCENARIO_UPDATED"
    TS_HINT_DELIVERED = "TS_HINT_DELIVERED"
    TS_EVALUATION_RESULT = "TS_EVALUATION_RESULT"
    FAULT_SIGNATURES_UPDATED = "FAULT_SIGNATURES_UPDATED"
    ERROR = "ERROR"


class ENEWSInboundMessage(BaseModel):
    type: ENEWSMessageType
    node_name: Optional[str] = None
    commands: List[str] = Field(default_factory=list)
    link_id: Optional[str] = None
    admin_up: Optional[bool] = None
    payload: Dict[str, Any] = Field(default_factory=dict)


class ENEWSOutboundMessage(BaseModel):
    type: ENEWSMessageType
    session_id: UUID
    node_name: Optional[str] = None
    revision: Optional[int] = None
    data: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
