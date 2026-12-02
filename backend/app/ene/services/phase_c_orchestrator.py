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
from app.ene.engines.hsrp_engine import HSRPEngine
from app.ene.engines.nat_engine import NATEngine
from app.ene.engines.ospf_engine import OSPFEngine
from app.ene.models.phase_c_models import ENEHSRPState, ENENATState, ENEOSPFState
from app.ene.repositories.ene_repositories import NetworkStateRepository, TopologyRepository
from app.ene.schemas.phase_c_schemas import PhaseCFaultSignature

logger = logging.getLogger(__name__)


class PhaseCOrchestratorService:
    """
    Reconciles Phase C Layer 3 engines in realistic Cisco operational order:
      1. Engine 6: OSPF Engine (updates session snapshot RIB with OSPF SPF routes)
      2. Engine 7: HSRP Engine (evaluates Active/Standby gateways & STP alignment)
      3. Engine 8: NAT Engine (syncs inside/outside boundaries, pools & static/PAT rules)
    """

    def __init__(self, db: AsyncSession, redis: Optional[Redis] = None) -> None:
        self.db = db
        self.redis = redis
        self.ospf_engine = OSPFEngine(db)
        self.hsrp_engine = HSRPEngine(db)
        self.nat_engine = NATEngine(db)

    async def _publish_event(self, envelope: ENEEventEnvelope) -> None:
        if not self.redis:
            return
        try:
            serialized = envelope.model_dump_json()
            await self.redis.xadd(ENE_REDIS_STREAM, {"event": serialized}, maxlen=10000)
            await self.redis.publish(envelope.channel(), serialized)
        except Exception as exc:
            logger.warning("ENE Phase C Redis publish skipped: %s", exc)

    async def reconcile_phase_c(
        self, session_id: UUID
    ) -> tuple[ENEOSPFState, ENEHSRPState, ENENATState, List[PhaseCFaultSignature]]:
        state_repo = NetworkStateRepository(self.db)
        snapshot = await state_repo.get_latest_snapshot(session_id)
        if not snapshot:
            raise ValueError(f"No Phase A Network Snapshot found for session '{session_id}'.")

        topology = await TopologyRepository(self.db).get_graph_by_session(session_id)
        if not topology:
            raise ValueError(f"No Phase A Topology Graph found for session '{session_id}'.")

        # 1. Engine 6: Converge OSPF & install SPF routes into device RIBs
        ospf_state = await self.ospf_engine.converge_ospf(session_id, snapshot, topology)
        for dev in snapshot.devices:
            non_ospf = [r for r in dev.rib_json if not str(r.get("protocol", "")).startswith("O")]
            dev_ospf = [
                {
                    "node": r["node"],
                    "prefix": r["prefix"],
                    "protocol": r["route_type"],
                    "ad": r["ad"],
                    "metric": r["metric"],
                    "next_hop": r["next_hop"],
                    "out_if": r["out_if"],
                }
                for r in ospf_state.spf_routes_json
                if r["node"] == dev.node_name
            ]
            dev.rib_json = non_ospf + dev_ospf
        await self.db.flush()

        # 2. Engine 7: Converge HSRP groups & STP alignment
        hsrp_state = await self.hsrp_engine.converge_hsrp(session_id, snapshot, topology)

        # 3. Engine 8: Sync NAT inside/outside interfaces, pools & rules
        nat_state = await self.nat_engine.sync_nat_state(session_id, snapshot)

        all_faults: List[PhaseCFaultSignature] = (
            await self.ospf_engine.collect_fault_signatures(session_id)
            + await self.hsrp_engine.collect_fault_signatures(session_id)
            + await self.nat_engine.collect_fault_signatures(session_id)
        )

        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.OSPF_CONVERGED,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"spf_runs": ospf_state.spf_runs, "routes": len(ospf_state.spf_routes_json)},
            )
        )
        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.HSRP_CONVERGED,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"groups": list(hsrp_state.groups_json.keys())},
            )
        )
        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.NAT_STATE_SYNCED,
                session_id=session_id,
                revision=snapshot.revision,
                payload={"rules": len(nat_state.rules_json)},
            )
        )
        if all_faults:
            await self._publish_event(
                ENEEventEnvelope(
                    event_type=ENEEventType.FAULT_SIGNATURES_DETECTED,
                    session_id=session_id,
                    revision=snapshot.revision,
                    payload={"phase": "C", "fault_count": len(all_faults)},
                )
            )

        return ospf_state, hsrp_state, nat_state, all_faults
