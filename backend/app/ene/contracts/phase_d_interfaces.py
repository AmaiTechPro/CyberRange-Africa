from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from app.ene.schemas.phase_d_schemas import (
    CCNALearningSummary,
    PacketExplainRequest,
    PacketExplainResponse,
    PacketFinalVerdict,
    PacketTraceHop,
    PacketTraceRequest,
    PacketTraceResponse,
    PacketVerificationRequest,
    PacketVerificationResponse,
    ProtocolVisualizationsBundle,
    TopologyOverlayBundle,
)


class FlowProcessorInterface(ABC):
    """Multi-hop L1-L4 simulation processor executing ARP, DHCP, STP, HSRP, ACL, OSPF, NAT & TTL."""

    @abstractmethod
    async def simulate_flow(
        self, request: PacketTraceRequest
    ) -> tuple[
        PacketFinalVerdict,
        str,
        str,
        str,
        List[PacketTraceHop],
        ProtocolVisualizationsBundle,
        TopologyOverlayBundle,
    ]:
        ...


class ExplanationEngineInterface(ABC):
    """Generates Boson ExSim / Cisco NetAcad / Packet Tracer Simulation educational notes."""

    @abstractmethod
    def build_learning_summary(
        self,
        request: PacketTraceRequest,
        verdict: PacketFinalVerdict,
        hops: List[PacketTraceHop],
        visuals: ProtocolVisualizationsBundle,
    ) -> CCNALearningSummary:
        ...


class PacketFlowGradingInterface(ABC):
    """Contract consumed by the Lab Grading Engine to verify reachability, NAT, ACL, OSPF & HSRP behavior."""

    @abstractmethod
    async def verify_packet_assertions(
        self, request: PacketVerificationRequest
    ) -> PacketVerificationResponse:
        ...


class PacketFlowEngineInterface(PacketFlowGradingInterface, ABC):
    """Engine 9 Contract: Packet Flow Visualization Engine (PFVE)."""

    @abstractmethod
    async def execute_trace(self, request: PacketTraceRequest) -> PacketTraceResponse:
        ...

    @abstractmethod
    async def explain_trace(self, request: PacketExplainRequest) -> PacketExplainResponse:
        ...

    @abstractmethod
    async def get_trace_history(self, session_id: UUID, limit: int = 25) -> List[PacketTraceResponse]:
        ...
