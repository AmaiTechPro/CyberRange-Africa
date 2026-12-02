from __future__ import annotations

import logging
import time
from typing import List, Optional
from uuid import UUID

from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_d_interfaces import PacketFlowEngineInterface
from app.ene.contracts.redis_events import (
    ENEEventEnvelope,
    ENEEventType,
    ENE_REDIS_STREAM,
)
from app.ene.engines.explanation_engine import ExplanationEngine
from app.ene.engines.flow_processor import FlowProcessor
from app.ene.models.phase_d_models import ENEPacketFlowState, ENEPacketTrace
from app.ene.repositories.phase_d_repositories import PacketFlowRepository
from app.ene.schemas.phase_d_schemas import (
    CCNALearningSummary,
    PacketAssertionResult,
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

logger = logging.getLogger(__name__)


class PacketFlowEngine(PacketFlowEngineInterface):
    """
    Engine 9: Packet Flow Visualization Engine (PFVE).
    Coordinates multi-hop packet simulation, Boson/NetAcad educational explanation
    generation, PostgreSQL persistence, Redis Stream/PubSub notifications,
    and automated CCNA lab grading assertions.
    """

    def __init__(self, db: AsyncSession, redis: Optional[Redis] = None) -> None:
        self.db = db
        self.redis = redis
        self.repo = PacketFlowRepository(db)
        self.explainer = ExplanationEngine()

    async def _publish_event(self, envelope: ENEEventEnvelope) -> None:
        if not self.redis:
            return
        try:
            serialized = envelope.model_dump_json()
            await self.redis.xadd(ENE_REDIS_STREAM, {"event": serialized}, maxlen=10000)
            await self.redis.publish(envelope.channel(), serialized)
        except Exception as exc:
            logger.warning("ENE Phase D Redis publish skipped: %s", exc)

    def _to_response(self, row: ENEPacketTrace) -> PacketTraceResponse:
        return PacketTraceResponse(
            trace_id=row.id,
            session_id=row.session_id,
            user_id=row.user_id,
            initiation_type=row.initiation_type,  # type: ignore[arg-type]
            trace_mode=row.trace_mode,  # type: ignore[arg-type]
            source_node=row.source_node,
            source_ip=row.source_ip,
            destination_target=row.destination_target,
            destination_ip=row.destination_ip,
            protocol=row.protocol,  # type: ignore[arg-type]
            src_port=row.src_port,
            dst_port=row.dst_port,
            verdict=PacketFinalVerdict(row.verdict),
            final_result=row.final_result,
            duration_ms=row.duration_ms,
            hops=[PacketTraceHop.model_validate(h) for h in row.hops_json],
            protocol_visualizations=ProtocolVisualizationsBundle.model_validate(row.protocol_visualizations_json),
            topology_overlay=TopologyOverlayBundle.model_validate(row.topology_overlay_json),
            ccna_learning=CCNALearningSummary.model_validate(row.ccna_learning_json),
            created_at=row.created_at,
        )

    async def execute_trace(self, request: PacketTraceRequest) -> PacketTraceResponse:
        t0 = time.perf_counter()
        flow_state = await self.repo.get_state_by_session(request.session_id)
        processor = FlowProcessor(self.db, arp_cache=flow_state.arp_cache_json if flow_state else {})

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.PACKET_TRACE_STARTED,
                session_id=request.session_id,
                node_name=request.source_node,
                payload={"protocol": request.protocol.value, "target": request.destination_target},
            )
        )

        verdict, final_result, resolved_src_ip, resolved_dst_ip, hops, visuals, overlay = await processor.simulate_flow(
            request
        )
        learning = self.explainer.build_learning_summary(request, verdict, hops, visuals)
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        trace_row = ENEPacketTrace(
            session_id=request.session_id,
            user_id=request.user_id,
            initiation_type=request.initiation_type.value,
            trace_mode=request.trace_mode.value,
            source_node=request.source_node,
            source_ip=resolved_src_ip,
            destination_target=request.destination_target,
            destination_ip=resolved_dst_ip,
            protocol=request.protocol.value,
            src_port=request.src_port,
            dst_port=request.dst_port,
            verdict=verdict.value,
            final_result=final_result,
            duration_ms=duration_ms,
            hops_json=[h.model_dump(mode="json") for h in hops],
            protocol_visualizations_json=visuals.model_dump(mode="json"),
            topology_overlay_json=overlay.model_dump(mode="json"),
            ccna_learning_json=learning.model_dump(mode="json"),
        )
        saved_trace = await self.repo.save_trace(trace_row)

        state = flow_state or ENEPacketFlowState(session_id=request.session_id)
        state.last_trace_id = saved_trace.id
        state.total_traces = (state.total_traces or 0) + 1
        if verdict == PacketFinalVerdict.DELIVERED:
            state.delivered_count = (state.delivered_count or 0) + 1
        else:
            state.dropped_count = (state.dropped_count or 0) + 1
        state.active_overlay_json = overlay.model_dump(mode="json")
        state.arp_cache_json = processor.arp_cache
        await self.repo.save_state(state)

        await self.db.commit()

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.PACKET_TRACE_COMPLETED,
                session_id=request.session_id,
                node_name=request.source_node,
                payload={
                    "trace_id": str(saved_trace.id),
                    "verdict": verdict.value,
                    "hop_count": len(hops),
                },
            )
        )

        return self._to_response(saved_trace)

    async def explain_trace(self, request: PacketExplainRequest) -> PacketExplainResponse:
        row = await self.repo.get_trace_by_id(request.trace_id)
        if not row:
            raise ValueError(f"Packet trace '{request.trace_id}' not found.")

        hops = [PacketTraceHop.model_validate(h) for h in row.hops_json]
        visuals = ProtocolVisualizationsBundle.model_validate(row.protocol_visualizations_json)
        synth_req = PacketTraceRequest(
            session_id=row.session_id,
            trace_mode=request.trace_mode,
            source_node=row.source_node,
            source_ip=row.source_ip,
            destination_target=row.destination_target,
            destination_ip=row.destination_ip,
            protocol=SupportedPacketProtocol(row.protocol),
        )
        learning = self.explainer.build_learning_summary(
            synth_req, PacketFinalVerdict(row.verdict), hops, visuals
        )
        return PacketExplainResponse(
            trace_id=row.id,
            trace_mode=request.trace_mode,
            verdict=PacketFinalVerdict(row.verdict),
            ccna_learning=learning,
            hop_explanations=[
                {
                    "hop_number": h.hop_number,
                    "device": h.device,
                    "action": h.final_forwarding_action,
                    "explanation": h.explanation,
                    "routing": h.routing_decision,
                    "acl": h.acl_decision,
                    "nat": h.nat_decision,
                    "hsrp": h.hsrp_decision,
                    "stp": h.stp_decision,
                }
                for h in hops
            ],
        )

    async def verify_packet_assertions(
        self, request: PacketVerificationRequest
    ) -> PacketVerificationResponse:
        results: List[PacketAssertionResult] = []
        for item in request.assertions:
            trace = await self.execute_trace(item.trace_request)
            checks_ok = trace.verdict == item.expected_verdict
            reasons: List[str] = [f"Verdict={trace.verdict.value} (expected {item.expected_verdict.value})"]

            if item.require_nat is not None:
                nat_happened = bool(trace.protocol_visualizations.nat.get("translated"))
                if nat_happened != item.require_nat:
                    checks_ok = False
                reasons.append(f"NAT_translated={nat_happened}")

            if item.expected_after_nat_ip:
                after_nat = trace.protocol_visualizations.nat.get("after_nat", "")
                if not after_nat.startswith(item.expected_after_nat_ip):
                    checks_ok = False
                reasons.append(f"after_nat={after_nat}")

            if item.expected_hsrp_gateway:
                gw = trace.protocol_visualizations.hsrp.get("resolved_active_gateway")
                if gw != item.expected_hsrp_gateway:
                    checks_ok = False
                reasons.append(f"hsrp_gateway={gw}")

            if item.expected_ospf_next_hop:
                nh = trace.protocol_visualizations.ospf.get("next_hop")
                if nh != item.expected_ospf_next_hop:
                    checks_ok = False
                reasons.append(f"ospf_next_hop={nh}")

            if item.expected_drop_node:
                drop_hop = next((h for h in trace.hops if h.final_forwarding_action == "DROPPED"), None)
                actual_drop = drop_hop.device if drop_hop else None
                if actual_drop != item.expected_drop_node:
                    checks_ok = False
                reasons.append(f"drop_node={actual_drop}")

            results.append(
                PacketAssertionResult(
                    name=item.name,
                    passed=checks_ok,
                    actual_verdict=trace.verdict,
                    expected_verdict=item.expected_verdict,
                    trace_id=trace.trace_id,
                    details="; ".join(reasons),
                )
            )

        passed_cnt = sum(1 for r in results if r.passed)
        total_cnt = len(results)
        score = round((passed_cnt / total_cnt) * 100.0, 2) if total_cnt > 0 else 100.0

        await self._publish_event(
            ENEEventEnvelope(
                event_type=ENEEventType.PACKET_VERIFICATION_COMPLETED,
                session_id=request.session_id,
                payload={"passed": passed_cnt, "total": total_cnt, "score_pct": score},
            )
        )

        return PacketVerificationResponse(
            session_id=request.session_id,
            all_passed=passed_cnt == total_cnt,
            score_pct=score,
            passed_count=passed_cnt,
            total_count=total_cnt,
            results=results,
        )

    async def get_trace_history(self, session_id: UUID, limit: int = 25) -> List[PacketTraceResponse]:
        rows = await self.repo.list_traces_by_session(session_id, limit=limit)
        return [self._to_response(r) for r in rows]
