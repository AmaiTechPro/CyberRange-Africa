from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from app.ene.models.ene_models import ENENetworkSnapshot, ENETopologyGraph
from app.ene.models.phase_b_models import ENEACLState, ENEDHCPState, ENESTPState
from app.ene.schemas.phase_b_schemas import (
    ACLPacketEvalRequest,
    ACLPacketEvalResponse,
    DHCPDORARequest,
    DHCPDORAResponse,
    ENEFaultSignature,
    PacketFlowVerdict,
)


class PacketFlowVerdictProvider(ABC):
    """Contract consumed by Phase D Packet Flow Visualization Engine."""

    @abstractmethod
    async def evaluate_packet_flow(self, session_id: UUID, **kwargs) -> PacketFlowVerdict:
        ...


class TroubleshootingFaultProvider(ABC):
    """Contract consumed by Phase E Troubleshooting Scenario Engine."""

    @abstractmethod
    async def collect_fault_signatures(self, session_id: UUID) -> List[ENEFaultSignature]:
        ...


class STPEngineInterface(PacketFlowVerdictProvider, TroubleshootingFaultProvider, ABC):
    """Engine 3 Contract: PVST+ / Rapid-PVST+ / MST-ready Spanning Tree Engine."""

    @abstractmethod
    async def converge_stp(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENESTPState:
        ...

    @abstractmethod
    async def can_packet_traverse_interface(
        self,
        session_id: UUID,
        node_name: str,
        interface: str,
        vlan_id: int = 1,
    ) -> PacketFlowVerdict:
        ...


class DHCPEngineInterface(PacketFlowVerdictProvider, TroubleshootingFaultProvider, ABC):
    """Engine 4 Contract: DHCP Server, Relay Agent, Pool & DORA Lease Engine."""

    @abstractmethod
    async def sync_dhcp_state(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENEDHCPState:
        ...

    @abstractmethod
    async def simulate_dora(
        self,
        session_id: UUID,
        request: DHCPDORARequest,
    ) -> DHCPDORAResponse:
        ...


class ACLEngineInterface(PacketFlowVerdictProvider, TroubleshootingFaultProvider, ABC):
    """Engine 5 Contract: Top-Down First-Match Standard/Extended/Named ACL Engine."""

    @abstractmethod
    async def sync_acl_state(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
    ) -> ENEACLState:
        ...

    @abstractmethod
    async def evaluate_packet(
        self,
        session_id: UUID,
        request: ACLPacketEvalRequest,
    ) -> ACLPacketEvalResponse:
        ...
