from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List
from uuid import UUID

from app.ene.models.ene_models import ENENetworkSnapshot, ENETopologyGraph
from app.ene.models.phase_c_models import ENEHSRPState, ENENATState, ENEOSPFState
from app.ene.schemas.phase_c_schemas import (
    HSRPGatewayResolutionRequest,
    HSRPGatewayResolutionResponse,
    NATTranslationRequest,
    NATTranslationResponse,
    OSPFRouteResolutionRequest,
    OSPFRouteResolutionResponse,
    PhaseCFaultSignature,
)


class PhaseCFaultProvider(ABC):
    @abstractmethod
    async def collect_fault_signatures(self, session_id: UUID) -> List[PhaseCFaultSignature]:
        ...


class OSPFEngineInterface(PhaseCFaultProvider, ABC):
    """Engine 6 Contract: Single-Area OSPFv2 (+ OSPFv3 foundations), Neighbor FSM, LSDB & SPF RIB."""

    @abstractmethod
    async def converge_ospf(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENEOSPFState:
        ...

    @abstractmethod
    async def resolve_route(
        self,
        session_id: UUID,
        request: OSPFRouteResolutionRequest,
    ) -> OSPFRouteResolutionResponse:
        ...


class HSRPEngineInterface(PhaseCFaultProvider, ABC):
    """Engine 7 Contract: HSRPv1/v2 Election, Virtual IP/MAC, Preemption & Interface Tracking."""

    @abstractmethod
    async def converge_hsrp(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENEHSRPState:
        ...

    @abstractmethod
    async def resolve_active_gateway(
        self,
        session_id: UUID,
        request: HSRPGatewayResolutionRequest,
    ) -> HSRPGatewayResolutionResponse:
        ...


class NATEngineInterface(PhaseCFaultProvider, ABC):
    """Engine 8 Contract: Static NAT, Dynamic NAT, PAT Overload & Cisco Order of Operations."""

    @abstractmethod
    async def sync_nat_state(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
    ) -> ENENATState:
        ...

    @abstractmethod
    async def translate_packet(
        self,
        session_id: UUID,
        request: NATTranslationRequest,
    ) -> NATTranslationResponse:
        ...
