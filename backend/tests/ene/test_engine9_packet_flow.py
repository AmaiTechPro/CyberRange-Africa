from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.engines.packet_flow_engine import PacketFlowEngine
from app.ene.models import phase_b_models, phase_c_models, phase_d_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_d_schemas import (
    OverlayColor,
    PacketExplainRequest,
    PacketFinalVerdict,
    PacketGradingAssertion,
    PacketTraceRequest,
    PacketVerificationRequest,
    SupportedPacketProtocol,
    TraceDetailMode,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine9_packet_flow_end_to_end_enterprise_trace_and_grading(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    # PC1 -> SW1 -> CORE-SW1 (HSRP Active + OSPF) -> EDGE-R1 (OSPF + PAT) -> Internet (8.8.8.8)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="PC1",
        device_role="endpoint",
        startup_config_text="!\nhostname PC1\ninterface eth0\n ip address 10.10.10.50 255.255.255.0\n no shutdown\n!\nend\n",
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="SW1",
        device_role="l2_switch",
        startup_config_text=(
            "!\nhostname SW1\n"
            "interface GigabitEthernet0/1\n switchport mode access\n switchport access vlan 10\n no shutdown\n!\n"
            "interface GigabitEthernet0/2\n switchport mode trunk\n switchport trunk allowed vlan 10\n no shutdown\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="CORE-SW1",
        device_role="l3_switch",
        startup_config_text=(
            "!\nhostname CORE-SW1\n"
            "spanning-tree vlan 10 priority 4096\n"
            "interface GigabitEthernet0/1\n switchport mode trunk\n switchport trunk allowed vlan 10\n no shutdown\n!\n"
            "interface Vlan10\n ip address 10.10.10.2 255.255.255.0\n standby 10 ip 10.10.10.1\n standby 10 priority 130\n standby 10 preempt\n no shutdown\n!\n"
            "interface GigabitEthernet0/2\n ip address 172.16.0.1 255.255.255.252\n no shutdown\n!\n"
            "router ospf 1\n router-id 10.255.255.1\n network 10.10.10.0 0.0.0.255 area 0\n network 172.16.0.0 0.0.0.3 area 0\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="EDGE-R1",
        device_role="router",
        startup_config_text=(
            "!\nhostname EDGE-R1\n"
            "interface GigabitEthernet0/0\n ip address 172.16.0.2 255.255.255.252\n ip nat inside\n no shutdown\n!\n"
            "interface GigabitEthernet0/1\n ip address 203.0.113.2 255.255.255.252\n ip nat outside\n ip access-group WAN_OUT out\n no shutdown\n!\n"
            "router ospf 1\n router-id 10.255.255.2\n network 172.16.0.0 0.0.0.3 area 0\n default-information originate always\n!\n"
            "access-list 10 permit 10.10.10.0 0.0.0.255\n"
            "ip nat inside source list 10 interface GigabitEthernet0/1 overload\n"
            "ip access-list extended WAN_OUT\n"
            " permit tcp 203.0.113.0 0.0.0.3 any eq 443\n"
            " deny tcp 203.0.113.0 0.0.0.3 any eq 23\n"
            " permit icmp any any\n"
            "!\n"
            "end\n"
        ),
    )

    await phase_a.build_session_topology(
        session_id=sample_session_id,
        links=[
            TopologyLinkInput(link_id="L1", src_node="PC1", src_if="eth0", dst_node="SW1", dst_if="GigabitEthernet0/1"),
            TopologyLinkInput(link_id="L2", src_node="SW1", src_if="GigabitEthernet0/2", dst_node="CORE-SW1", dst_if="GigabitEthernet0/1"),
            TopologyLinkInput(link_id="L3", src_node="CORE-SW1", src_if="GigabitEthernet0/2", dst_node="EDGE-R1", dst_if="GigabitEthernet0/0"),
        ],
    )

    await PhaseBOrchestratorService(db_session).reconcile_phase_b(sample_session_id)
    await PhaseCOrchestratorService(db_session).reconcile_phase_c(sample_session_id)

    pfve = PacketFlowEngine(db_session)

    # 1. HTTPS trace: PC1 -> SW1 -> CORE-SW1 (HSRP) -> EDGE-R1 (OSPF + PAT) -> Internet (8.8.8.8)
    https_trace = await pfve.execute_trace(
        PacketTraceRequest(
            session_id=sample_session_id,
            trace_mode=TraceDetailMode.EXPERT,
            source_node="PC1",
            source_ip="10.10.10.50",
            source_vlan=10,
            gateway_ip="10.10.10.1",
            destination_target="Web Server",
            destination_ip="8.8.8.8",
            protocol=SupportedPacketProtocol.HTTPS,
        )
    )
    assert https_trace.verdict == PacketFinalVerdict.DELIVERED
    assert [h.device for h in https_trace.hops] == ["PC1", "SW1", "CORE-SW1", "EDGE-R1", "Web Server"]
    assert https_trace.protocol_visualizations.arp.triggered is True
    assert https_trace.protocol_visualizations.hsrp["resolved_active_gateway"] == "CORE-SW1"
    assert https_trace.protocol_visualizations.nat["after_nat"].startswith("203.0.113.2:")
    assert any(n.color == OverlayColor.BLUE for n in https_trace.topology_overlay.nodes)

    # Re-explain in BASIC mode
    basic_exp = await pfve.explain_trace(
        PacketExplainRequest(trace_id=https_trace.trace_id, trace_mode=TraceDetailMode.BASIC)
    )
    assert basic_exp.verdict == PacketFinalVerdict.DELIVERED
    assert len(basic_exp.ccna_learning.step_by_step_notes) == 5

    # 2. Automated Grading Verification: HTTPS succeeds with NAT, Telnet (TCP/23) is blocked by WAN_OUT ACL
    grading = await pfve.verify_packet_assertions(
        PacketVerificationRequest(
            session_id=sample_session_id,
            assertions=[
                PacketGradingAssertion(
                    name="Verify HTTPS reaches Internet with PAT translation",
                    expected_verdict=PacketFinalVerdict.DELIVERED,
                    require_nat=True,
                    expected_after_nat_ip="203.0.113.2",
                    expected_hsrp_gateway="CORE-SW1",
                    trace_request=PacketTraceRequest(
                        session_id=sample_session_id,
                        source_node="PC1",
                        source_ip="10.10.10.50",
                        source_vlan=10,
                        gateway_ip="10.10.10.1",
                        destination_target="Web Server",
                        destination_ip="8.8.8.8",
                        protocol=SupportedPacketProtocol.HTTPS,
                    ),
                ),
                PacketGradingAssertion(
                    name="Verify Telnet is blocked by EDGE-R1 outbound ACL",
                    expected_verdict=PacketFinalVerdict.DROPPED_ACL,
                    expected_drop_node="EDGE-R1",
                    trace_request=PacketTraceRequest(
                        session_id=sample_session_id,
                        source_node="PC1",
                        source_ip="10.10.10.50",
                        source_vlan=10,
                        gateway_ip="10.10.10.1",
                        destination_target="Web Server",
                        destination_ip="8.8.8.8",
                        protocol=SupportedPacketProtocol.TCP,
                        dst_port=23,
                    ),
                ),
            ],
        )
    )
    assert grading.all_passed is True
    assert grading.score_pct == 100.0
