from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from uuid import UUID

from app.ene.models.ene_models import (
    ENEConfigRegistry,
    ENEConfigRevision,
    ENENetworkSnapshot,
    ENETopologyGraph,
)
from app.ene.schemas.ene_schemas import (
    DeviceRuntimeInput,
    ParsedIOSConfig,
    TopologyLinkInput,
)


class ConfigurationRegistryInterface(ABC):
    """Engine 0 Contract: Authoritative separation of declarative IOS config from runtime state."""

    @abstractmethod
    def parse_ios_config(self, raw_text: str, default_hostname: str = "Router") -> ParsedIOSConfig:
        ...

    @abstractmethod
    def render_ios_config(self, parsed: ParsedIOSConfig) -> str:
        ...

    @abstractmethod
    async def initialize_device(
        self,
        session_id: UUID,
        node_name: str,
        device_role: str = "router",
        startup_config_text: str = "",
    ) -> ENEConfigRegistry:
        ...

    @abstractmethod
    async def apply_commands(
        self,
        session_id: UUID,
        node_name: str,
        commands: List[str],
        cli_mode: str = "config",
        actor: str = "student",
    ) -> ENEConfigRegistry:
        ...

    @abstractmethod
    async def copy_running_to_startup(
        self,
        session_id: UUID,
        node_name: str,
        actor: str = "student",
        label: str = "write memory",
    ) -> ENEConfigRevision:
        ...

    @abstractmethod
    async def reload_device(
        self,
        session_id: UUID,
        node_name: str,
        actor: str = "student",
    ) -> ENEConfigRegistry:
        ...

    @abstractmethod
    async def rollback_to_revision(
        self,
        session_id: UUID,
        node_name: str,
        target_revision: int,
        actor: str = "student",
    ) -> ENEConfigRegistry:
        ...


class NetworkStateEngineInterface(ABC):
    """Engine 1 Contract: Reconciles declarative config + live runtime telemetry into versioned snapshots."""

    @abstractmethod
    async def reconcile_session(
        self,
        session_id: UUID,
        trigger_source: str,
        runtime_devices: Optional[List[DeviceRuntimeInput]] = None,
    ) -> ENENetworkSnapshot:
        ...

    @abstractmethod
    async def get_latest_snapshot(self, session_id: UUID) -> Optional[ENENetworkSnapshot]:
        ...


class TopologyEngineInterface(ABC):
    """Engine 2 Contract: Computes L1/L2/L3 graph adjacencies, VLAN broadcast domains, and subnets."""

    @abstractmethod
    async def rebuild_topology(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        explicit_links: Optional[List[TopologyLinkInput]] = None,
    ) -> ENETopologyGraph:
        ...

    @abstractmethod
    async def set_link_admin_state(
        self,
        session_id: UUID,
        link_id: str,
        admin_up: bool,
    ) -> ENETopologyGraph:
        ...
