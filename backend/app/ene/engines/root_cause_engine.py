from __future__ import annotations

from typing import Any, Dict, List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_e_interfaces import RootCauseEngineInterface
from app.ene.engines.acl_engine import ACLEngine
from app.ene.engines.dhcp_engine import DHCPEngine
from app.ene.engines.hsrp_engine import HSRPEngine
from app.ene.engines.nat_engine import NATEngine
from app.ene.engines.ospf_engine import OSPFEngine
from app.ene.engines.stp_engine import STPEngine
from app.ene.repositories.ene_repositories import NetworkStateRepository, TopologyRepository
from app.ene.repositories.phase_d_repositories import PacketFlowRepository
from app.ene.schemas.phase_e_schemas import RootCauseCorrelationReport


class RootCauseEngine(RootCauseEngineInterface):
    """
    Engine 10B: Cross-Engine Root Cause Correlation Engine.
    Correlates Topology State + Interface L1/L2 State + STP/DHCP/ACL + OSPF/HSRP/NAT
    + Packet Flow Visualization Verdicts to isolate the primary root cause vs symptoms.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def correlate_root_cause(self, session_id: UUID) -> RootCauseCorrelationReport:
        snap = await NetworkStateRepository(self.db).get_latest_snapshot(session_id)
        topo = await TopologyRepository(self.db).get_graph_by_session(session_id)
        pf_state = await PacketFlowRepository(self.db).get_state_by_session(session_id)

        correlated: List[Dict[str, Any]] = []
        symptoms: List[str] = []
        affected_devices: List[str] = []

        # 1. Layer 1 / Layer 2 Interface & Link Inspection
        if snap:
            for dev in snap.devices:
                for if_name, idata in dev.interfaces_json.items():
                    if not idata.get("admin_up", True):
                        correlated.append(
                            {
                                "layer": "L1",
                                "fault_code": "L1_INTERFACE_SHUTDOWN",
                                "severity": "CRITICAL",
                                "node_name": dev.node_name,
                                "interface": if_name,
                                "summary": f"Interface {dev.node_name}:{if_name} is administratively down (shutdown).",
                            }
                        )
                        symptoms.append(f"{dev.node_name}:{if_name} is administratively down/down.")
                        affected_devices.append(dev.node_name)

        if topo:
            for lk in topo.links:
                if not lk.oper_up:
                    correlated.append(
                        {
                            "layer": "L1",
                            "fault_code": "L1_CABLE_DISCONNECT",
                            "severity": "CRITICAL",
                            "node_name": lk.src_node,
                            "interface": lk.src_if,
                            "summary": f"Link {lk.link_id} ({lk.src_node}:{lk.src_if} <-> {lk.dst_node}:{lk.dst_if}) is down.",
                        }
                    )
                    symptoms.append(f"Link {lk.link_id} is down/down.")
                    affected_devices.extend([lk.src_node, lk.dst_node])

        # 2. Collect Phase B & Phase C Fault Signatures
        phase_b_faults = (
            await STPEngine(self.db).collect_fault_signatures(session_id)
            + await DHCPEngine(self.db).collect_fault_signatures(session_id)
            + await ACLEngine(self.db).collect_fault_signatures(session_id)
        )
        for f in phase_b_faults:
            correlated.append(f.model_dump(mode="json"))
            symptoms.append(f.summary)
            affected_devices.append(f.node_name)

        phase_c_faults = (
            await OSPFEngine(self.db).collect_fault_signatures(session_id)
            + await HSRPEngine(self.db).collect_fault_signatures(session_id)
            + await NATEngine(self.db).collect_fault_signatures(session_id)
        )
        for f in phase_c_faults:
            correlated.append(f.model_dump(mode="json"))
            symptoms.append(f.summary)
            affected_devices.append(f.node_name)

        # Deduplicate affected devices preserving order
        unique_devices = list(dict.fromkeys(affected_devices))

        if not correlated:
            return RootCauseCorrelationReport(
                session_id=session_id,
                root_cause="No active faults detected; topology, control plane, and forwarding plane are healthy.",
                primary_fault_type=None,
                affected_devices=[],
                contributing_causes=[],
                symptoms=[],
                protocol_impact={"packet_flow_drops": pf_state.dropped_count if pf_state else 0},
                correlated_faults=[],
            )

        # Bottom-up OSI prioritization: L1 -> STP -> DHCP/ACL -> HSRP -> OSPF -> NAT
        primary = correlated[0]
        contributing = [c["summary"] for c in correlated[1:]]

        return RootCauseCorrelationReport(
            session_id=session_id,
            root_cause=primary["summary"],
            primary_fault_type=primary["fault_code"],
            affected_devices=unique_devices,
            contributing_causes=contributing,
            symptoms=list(dict.fromkeys(symptoms)),
            protocol_impact={
                "total_faults": len(correlated),
                "packet_flow_drops": pf_state.dropped_count if pf_state else 0,
            },
            correlated_faults=correlated,
        )

    async def suggest_symptoms(self, session_id: UUID) -> List[str]:
        report = await self.correlate_root_cause(session_id)
        return report.symptoms
