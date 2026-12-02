from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_b_schemas import ACLPacketEvalRequest, DHCPDORARequest
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_phase_b_end_to_end_stp_dhcp_acl_and_fault_signatures(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="SW1",
        device_role="l3_switch",
        startup_config_text=(
            "!\nhostname SW1\n"
            "interface GigabitEthernet0/1\n switchport mode trunk\n switchport trunk native vlan 99\n no shutdown\n!\n"
            "interface Vlan10\n ip address 10.10.10.1 255.255.255.0\n ip access-group VLAN10_IN in\n no shutdown\n!\n"
            "ip dhcp pool POOL10\n network 10.10.10.0 255.255.255.0\n default-router 10.10.99.1\n!\n"
            "ip access-list extended VLAN10_IN\n permit ip 10.10.10.0 0.0.0.255 any\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="SW2",
        device_role="l2_switch",
        startup_config_text=(
            "!\nhostname SW2\n"
            "interface GigabitEthernet0/1\n switchport mode trunk\n switchport trunk native vlan 1\n no shutdown\n!\n"
            "end\n"
        ),
    )
    await phase_a.build_session_topology(
        session_id=sample_session_id,
        links=[
            TopologyLinkInput(
                link_id="TRK-1",
                src_node="SW1",
                src_if="GigabitEthernet0/1",
                dst_node="SW2",
                dst_if="GigabitEthernet0/1",
            )
        ],
    )

    phase_b = PhaseBOrchestratorService(db_session)
    _, _, _, faults = await phase_b.reconcile_phase_b(sample_session_id)

    fault_codes = {f.fault_code for f in faults}
    assert "STP_NATIVE_VLAN_MISMATCH" in fault_codes
    assert "DHCP_WRONG_DEFAULT_GATEWAY" in fault_codes

    # Verify Packet-Flow Verdict chain: STP -> DHCP -> ACL
    stp_verdict = await phase_b.stp_engine.can_packet_traverse_interface(
        sample_session_id, "SW1", "GigabitEthernet0/1", vlan_id=1
    )
    assert stp_verdict.permitted is True

    dora = await phase_b.dhcp_engine.simulate_dora(
        sample_session_id,
        DHCPDORARequest(
            client_node="HOST-A",
            client_mac="00:11:22:33:44:55",
            ingress_switch_or_router="SW1",
            ingress_interface="Vlan10",
            vlan_id=10,
        ),
    )
    assert dora.success is True

    acl_eval = await phase_b.acl_engine.evaluate_packet(
        sample_session_id,
        ACLPacketEvalRequest(
            node_name="SW1",
            interface="Vlan10",
            direction="in",
            protocol="icmp",
            src_ip=dora.assigned_ip,
            dst_ip="1.1.1.1",
        ),
    )
    assert acl_eval.verdict.permitted is True
