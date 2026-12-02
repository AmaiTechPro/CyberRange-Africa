from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models, phase_c_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_c_schemas import (
    HSRPGatewayResolutionRequest,
    NATTranslationRequest,
    OSPFRouteResolutionRequest,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_phase_c_enterprise_end_to_end_hsrp_ospf_nat_and_failure_diagnostics(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    # CORE-SW1: HSRP Active + OSPF Area 0
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="CORE-SW1",
        device_role="l3_switch",
        startup_config_text=(
            "!\nhostname CORE-SW1\n"
            "spanning-tree vlan 10 priority 4096\n"
            "interface Vlan10\n ip address 10.10.10.2 255.255.255.0\n standby 10 ip 10.10.10.1\n standby 10 priority 120\n standby 10 preempt\n no shutdown\n!\n"
            "interface GigabitEthernet0/1\n ip address 172.16.0.1 255.255.255.252\n no shutdown\n!\n"
            "router ospf 1\n router-id 10.255.255.1\n network 10.10.10.0 0.0.0.255 area 0\n network 172.16.0.0 0.0.0.3 area 0\n!\n"
            "end\n"
        ),
    )
    # EDGE-R1: OSPF Area 0 + PAT Overload to ISP
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="EDGE-R1",
        device_role="router",
        startup_config_text=(
            "!\nhostname EDGE-R1\n"
            "interface GigabitEthernet0/0\n ip address 172.16.0.2 255.255.255.252\n ip nat inside\n no shutdown\n!\n"
            "interface GigabitEthernet0/1\n ip address 198.51.100.2 255.255.255.252\n ip nat outside\n no shutdown\n!\n"
            "router ospf 1\n router-id 10.255.255.2\n network 172.16.0.0 0.0.0.3 area 0\n default-information originate always\n!\n"
            "access-list 10 permit 10.10.10.0 0.0.0.255\n"
            "ip nat inside source list 10 interface GigabitEthernet0/1 overload\n"
            "end\n"
        ),
    )
    await phase_a.build_session_topology(
        session_id=sample_session_id,
        links=[
            TopologyLinkInput(
                link_id="CORE1-EDGE1",
                src_node="CORE-SW1",
                src_if="GigabitEthernet0/1",
                dst_node="EDGE-R1",
                dst_if="GigabitEthernet0/0",
            )
        ],
    )

    await PhaseBOrchestratorService(db_session).reconcile_phase_b(sample_session_id)
    phase_c = PhaseCOrchestratorService(db_session)
    ospf, hsrp, nat, faults = await phase_c.reconcile_phase_c(sample_session_id)

    assert len(faults) == 0

    # Step 1: Host resolves HSRP VIP 10.10.10.1 -> CORE-SW1
    gw = await phase_c.hsrp_engine.resolve_active_gateway(
        sample_session_id,
        HSRPGatewayResolutionRequest(host_ip="10.10.10.50", gateway_vip="10.10.10.1", vlan_id=10),
    )
    assert gw.resolved_active_gateway == "CORE-SW1"

    # Step 2: CORE-SW1 resolves default route 0.0.0.0/0 via OSPF O*E2 -> EDGE-R1 (172.16.0.2)
    rt = await phase_c.ospf_engine.resolve_route(
        sample_session_id,
        OSPFRouteResolutionRequest(node_name="CORE-SW1", destination_ip="8.8.8.8"),
    )
    assert rt.resolved is True
    assert rt.route_type == "O*E2"
    assert rt.next_hop == "172.16.0.2"

    # Step 3: EDGE-R1 translates 10.10.10.50:5000 -> 198.51.100.2:1024 via PAT Overload
    pat = await phase_c.nat_engine.translate_packet(
        sample_session_id,
        NATTranslationRequest(
            node_name="EDGE-R1",
            ingress_interface="GigabitEthernet0/0",
            egress_interface="GigabitEthernet0/1",
            protocol="tcp",
            src_ip="10.10.10.50",
            src_port=5000,
            dst_ip="8.8.8.8",
            dst_port=443,
        ),
    )
    assert pat.translated is True
    assert pat.after_nat == "198.51.100.2:1024"
