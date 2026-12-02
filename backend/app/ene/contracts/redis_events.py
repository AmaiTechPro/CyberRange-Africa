from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


ENE_REDIS_STREAM = "ene:events:stream"
ENE_REDIS_PUBSUB_PREFIX = "ene:pubsub:session"


class ENEEventType(str, Enum):
    # Engine 0 Events
    CONFIG_INITIALIZED = "ene.config.initialized"
    CONFIG_RUNNING_UPDATED = "ene.config.running_updated"
    CONFIG_STARTUP_COMMITTED = "ene.config.startup_committed"
    CONFIG_RELOADED = "ene.config.reloaded"
    CONFIG_ROLLED_BACK = "ene.config.rolled_back"

    # Engine 1 Events
    NETWORK_STATE_RECONCILED = "ene.state.reconciled"
    NETWORK_STATE_DIVERGED = "ene.state.diverged"

    # Engine 2 Events
    TOPOLOGY_REBUILT = "ene.topology.rebuilt"
    TOPOLOGY_LINK_CHANGED = "ene.topology.link_changed"

    # Engine 3: STP Events
    STP_CONVERGED = "ene.stp.converged"
    STP_ROOT_CHANGED = "ene.stp.root_changed"
    STP_BPDU_GUARD_TRIPPED = "ene.stp.bpdu_guard_tripped"

    # Engine 4: DHCP Events
    DHCP_STATE_SYNCED = "ene.dhcp.state_synced"
    DHCP_LEASE_ASSIGNED = "ene.dhcp.lease_assigned"
    DHCP_POOL_EXHAUSTED = "ene.dhcp.pool_exhausted"

    # Engine 5: ACL Events
    ACL_STATE_SYNCED = "ene.acl.state_synced"
    ACL_PACKET_DENIED = "ene.acl.packet_denied"

    # Engine 6: OSPF Events
    OSPF_CONVERGED = "ene.ospf.converged"
    OSPF_NEIGHBOR_STATE_CHANGED = "ene.ospf.neighbor_state_changed"
    OSPF_SPF_EXECUTED = "ene.ospf.spf_executed"

    # Engine 7: HSRP Events
    HSRP_CONVERGED = "ene.hsrp.converged"
    HSRP_ACTIVE_CHANGED = "ene.hsrp.active_changed"
    HSRP_TRACK_DECREMENTED = "ene.hsrp.track_decremented"

    # Engine 8: NAT Events
    NAT_STATE_SYNCED = "ene.nat.state_synced"
    NAT_TRANSLATION_CREATED = "ene.nat.translation_created"
    NAT_POOL_EXHAUSTED = "ene.nat.pool_exhausted"

    # Engine 9: Packet Flow Visualization Events
    PACKET_TRACE_STARTED = "ene.packetflow.trace_started"
    PACKET_TRACE_COMPLETED = "ene.packetflow.trace_completed"
    PACKET_VERIFICATION_COMPLETED = "ene.packetflow.verification_completed"

    # Engine 10: Troubleshooting Scenario Engine Events
    TS_SCENARIO_GENERATED = "ene.troubleshooting.scenario_generated"
    TS_FAULT_INJECTED = "ene.troubleshooting.fault_injected"
    TS_HINT_REQUESTED = "ene.troubleshooting.hint_requested"
    TS_RESOLUTION_VERIFIED = "ene.troubleshooting.resolution_verified"
    TS_STUDENT_EVALUATED = "ene.troubleshooting.student_evaluated"

    # Troubleshooting Fault Event
    FAULT_SIGNATURES_DETECTED = "ene.faults.detected"


class ENEEventEnvelope(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    event_type: ENEEventType
    session_id: UUID
    node_name: Optional[str] = None
    revision: int = 1
    payload: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def channel(self) -> str:
        return f"{ENE_REDIS_PUBSUB_PREFIX}:{self.session_id}"
