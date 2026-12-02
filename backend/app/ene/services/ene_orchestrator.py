from __future__ import annotations

import logging
from typing import List, Optional
from uuid import UUID

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.redis_events import (
    ENEEventEnvelope,
    ENEEventType,
    ENE_REDIS_STREAM,
)
from app.ene.engines.config_registry_engine import ConfigurationRegistryEngine
from app.ene.engines.network_state_engine import NetworkStateEngine
from app.ene.engines.topology_engine import TopologyEngine
from app.ene.models.ene_models import (
    ENEConfigRegistry,
    ENEConfigRevision,
    ENENetworkSnapshot,
    ENETopologyGraph,
)
from app.ene.schemas.ene_schemas import (
    DeviceRuntimeInput,
    TopologyLinkInput,
)

logger = logging.getLogger(__name__)


class ENEOrchestratorService:
    """
    Coordinates the Phase A deterministic pipeline in strict sequence:
      Engine 0 (Configuration Registry) -> Engine 1 (Network State) -> Engine 2 (Topology)
    and publishes Redis Stream + Pub/Sub events for WebSocket subscribers.
    """

    def __init__(self, db: AsyncSession, redis: Optional[Redis] = None) -> None:
        self.db = db
        self.redis = redis
        self.engine0 = ConfigurationRegistryEngine(db)
        self.engine1 = NetworkStateEngine(db)
        self.engine2 = TopologyEngine(db)

    async def _publish_event(self, envelope: ENEEventEnvelope) -> None:
        if not self.redis:
            return
        try:
            serialized = envelope.model_dump_json()
            await self.redis.xadd(ENE_REDIS_STREAM, {"event": serialized}, maxlen=10000)
            await self.redis.publish(envelope.channel(), serialized)
        except Exception as exc:
            logger.warning("ENE Redis publish skipped: %s", exc)

    async def initialize_node_pipeline(
        self,
        session_id: UUID,
        node_name: str,
        device_role: str = "router",
        startup_config_text: str = "",
    ) -> tuple[ENEConfigRegistry, ENENetworkSnapshot, ENETopologyGraph]:
        registry = await self.engine0.initialize_device(
            session_id=session_id,
            node_name=node_name,
            device_role=device_role,
            startup_config_text=startup_config_text,
        )
        snapshot = await self.engine1.reconcile_session(
            session_id=session_id, trigger_source="config_initialized"
        )
        topology = await self.engine2.rebuild_topology(session_id=session_id, snapshot=snapshot)
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.CONFIG_INITIALIZED,
                session_id=session_id,
                node_name=node_name,
                revision=snapshot.revision,
                payload={"running_hash": registry.running_hash},
            )
        )
        return registry, snapshot, topology

    async def apply_cli_pipeline(
        self,
        session_id: UUID,
        node_name: str,
        commands: List[str],
        cli_mode: str = "config",
        actor: str = "student",
    ) -> tuple[ENEConfigRegistry, ENENetworkSnapshot, ENETopologyGraph]:
        # Step 1: Engine 0 mutates running-config only
        registry = await self.engine0.apply_commands(
            session_id=session_id,
            node_name=node_name,
            commands=commands,
            cli_mode=cli_mode,
            actor=actor,
        )
        # Step 2: Engine 1 reconciles operational runtime snapshot from Engine 0
        snapshot = await self.engine1.reconcile_session(
            session_id=session_id, trigger_source="cli_commit"
        )
        # Step 3: Engine 2 updates L1/L2/L3 topology graph from Engine 1 snapshot
        topology = await self.engine2.rebuild_topology(session_id=session_id, snapshot=snapshot)
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.CONFIG_RUNNING_UPDATED,
                session_id=session_id,
                node_name=node_name,
                revision=snapshot.revision,
                payload={"is_dirty": registry.is_dirty, "running_hash": registry.running_hash},
            )
        )
        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.NETWORK_STATE_RECONCILED,
                session_id=session_id,
                node_name=node_name,
                revision=snapshot.revision,
                payload={"checksum": snapshot.state_checksum},
            )
        )
        return registry, snapshot, topology

    async def commit_startup_config(
        self,
        session_id: UUID,
        node_name: str,
        actor: str = "student",
        label: str = "write memory",
    ) -> ENEConfigRevision:
        rev = await self.engine0.copy_running_to_startup(
            session_id=session_id, node_name=node_name, actor=actor, label=label
        )
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.CONFIG_STARTUP_COMMITTED,
                session_id=session_id,
                node_name=node_name,
                revision=rev.revision_number,
                payload={"config_hash": rev.config_hash},
            )
        )
        return rev

    async def reload_node_pipeline(
        self,
        session_id: UUID,
        node_name: str,
        actor: str = "student",
    ) -> tuple[ENEConfigRegistry, ENENetworkSnapshot, ENETopologyGraph]:
        registry = await self.engine0.reload_device(
            session_id=session_id, node_name=node_name, actor=actor
        )
        snapshot = await self.engine1.reconcile_session(
            session_id=session_id, trigger_source="device_reload"
        )
        topology = await self.engine2.rebuild_topology(session_id=session_id, snapshot=snapshot)
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.CONFIG_RELOADED,
                session_id=session_id,
                node_name=node_name,
                revision=snapshot.revision,
                payload={"running_hash": registry.running_hash},
            )
        )
        return registry, snapshot, topology

    async def rollback_node_pipeline(
        self,
        session_id: UUID,
        node_name: str,
        target_revision: int,
        actor: str = "student",
    ) -> tuple[ENEConfigRegistry, ENENetworkSnapshot, ENETopologyGraph]:
        registry = await self.engine0.rollback_to_revision(
            session_id=session_id,
            node_name=node_name,
            target_revision=target_revision,
            actor=actor,
        )
        snapshot = await self.engine1.reconcile_session(
            session_id=session_id, trigger_source=f"rollback_rev_{target_revision}"
        )
        topology = await self.engine2.rebuild_topology(session_id=session_id, snapshot=snapshot)
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.CONFIG_ROLLED_BACK,
                session_id=session_id,
                node_name=node_name,
                revision=snapshot.revision,
                payload={"target_revision": target_revision},
            )
        )
        return registry, snapshot, topology

    async def ingest_runtime_telemetry(
        self,
        session_id: UUID,
        trigger_source: str,
        runtime_devices: List[DeviceRuntimeInput],
    ) -> tuple[ENENetworkSnapshot, ENETopologyGraph]:
        snapshot = await self.engine1.reconcile_session(
            session_id=session_id,
            trigger_source=trigger_source,
            runtime_devices=runtime_devices,
        )
        topology = await self.engine2.rebuild_topology(session_id=session_id, snapshot=snapshot)
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.NETWORK_STATE_RECONCILED,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"checksum": snapshot.state_checksum},
            )
        )
        return snapshot, topology

    async def build_session_topology(
        self,
        session_id: UUID,
        links: List[TopologyLinkInput],
    ) -> ENETopologyGraph:
        snapshot = await self.engine1.get_latest_snapshot(session_id)
        if not snapshot:
            snapshot = await self.engine1.reconcile_session(
                session_id=session_id, trigger_source="topology_init"
            )
        topology = await self.engine2.rebuild_topology(
            session_id=session_id, snapshot=snapshot, explicit_links=links
        )
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.TOPOLOGY_REBUILT,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"link_count": len(topology.links)},
            )
        )
        return topology

    async def toggle_topology_link(
        self,
        session_id: UUID,
        link_id: str,
        admin_up: bool,
    ) -> ENETopologyGraph:
        topology = await self.engine2.set_link_admin_state(
            session_id=session_id, link_id=link_id, admin_up=admin_up
        )
        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.TOPOLOGY_LINK_CHANGED,
                session_id=session_id,
                revision=topology.snapshot_revision,
                payload={"link_id": link_id, "admin_up": admin_up},
            )
        )
        return topology
