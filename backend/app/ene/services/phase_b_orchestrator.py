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
from app.ene.engines.acl_engine import ACLEngine
from app.ene.engines.dhcp_engine import DHCPEngine
from app.ene.engines.stp_engine import STPEngine
from app.ene.models.phase_b_models import ENEACLState, ENEDHCPState, ENESTPState
from app.ene.repositories.ene_repositories import NetworkStateRepository, TopologyRepository
from app.ene.schemas.phase_b_schemas import ENEFaultSignature

logger = logging.getLogger(__name__)


class PhaseBOrchestratorService:
    """
    Reconciles Phase B engines (Engine 3: STP -> Engine 4: DHCP -> Engine 5: ACL)
    against Phase A's latest Network State Snapshot and Topology Graph, emitting
    Redis Stream + Pub/Sub notifications for live UI and WebSocket clients.
    """

    def __init__(self, db: AsyncSession, redis: Optional[Redis] = None) -> None:
        self.db = db
        self.redis = redis
        self.stp_engine = STPEngine(db)
        self.dhcp_engine = DHCPEngine(db)
        self.acl_engine = ACLEngine(db)

    async def _publish_event(self, envelope: ENEEventEnvelope) -> None:
        if not self.redis:
            return
        try:
            serialized = envelope.model_dump_json()
            await self.redis.xadd(ENE_REDIS_STREAM, {"event": serialized}, maxlen=10000)
            await self.redis.publish(envelope.channel(), serialized)
        except Exception as exc:
            logger.warning("ENE Phase B Redis publish skipped: %s", exc)

    async def reconcile_phase_b(
        self, session_id: UUID
    ) -> tuple[ENESTPState, ENEDHCPState, ENEACLState, List[ENEFaultSignature]]:
        snapshot = await NetworkStateRepository(self.db).get_latest_snapshot(session_id)
        if not snapshot:
            raise ValueError(f"No Phase A Network Snapshot found for session '{session_id}'.")

        topology = await TopologyRepository(self.db).get_graph_by_session(session_id)
        if not topology:
            raise ValueError(f"No Phase A Topology Graph found for session '{session_id}'.")

        # 1. Engine 3: Converge Spanning Tree Protocol (Layer 2 foundation)
        stp_state = await self.stp_engine.converge_stp(session_id, snapshot, topology)

        # 2. Engine 4: Synchronize DHCP Pools, Relays & Utilization
        dhcp_state = await self.dhcp_engine.sync_dhcp_state(session_id, snapshot, topology)

        # 3. Engine 5: Synchronize ACL Definitions, Bindings & Hit Counters
        acl_state = await self.acl_engine.sync_acl_state(session_id, snapshot)

        all_faults: List[ENEFaultSignature] = (
            await self.stp_engine.collect_fault_signatures(session_id)
            + await self.dhcp_engine.collect_fault_signatures(session_id)
            + await self.acl_engine.collect_fault_signatures(session_id)
        )

        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.STP_CONVERGED,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"mode": stp_state.stp_mode, "roots": stp_state.root_bridges_json},
            )
        )
        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.DHCP_STATE_SYNCED,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"pool_count": len(dhcp_state.pools_json)},
            )
        )
        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.ACL_STATE_SYNCED,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"node_count": len(acl_state.node_acls_json)},
            )
        )
        if all_faults:
            await self._publish_event(
                ENEEventEnvelope(
                    event_type=ENEEventType.FAULT_SIGNATURES_DETECTED,
                    session_id=session_id,
                    revision=snapshot.revision,
                    payload={"fault_count": len(all_faults)},
                )
            )

        return stp_state, dhcp_state, acl_state, all_faults
