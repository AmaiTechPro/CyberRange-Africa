from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models  # noqa: F401
from app.ene.schemas.phase_b_schemas import DHCPDORARequest
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine4_dhcp_dora_exclusions_and_relay(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="DHCP-R1",
        device_role="router",
        startup_config_text=(
            "!\nhostname DHCP-R1\n"
            "ip dhcp excluded-address 10.10.20.1 10.10.20.10\n"
            "ip dhcp pool VLAN20_POOL\n"
            " network 10.10.20.0 255.255.255.0\n"
            " default-router 10.10.20.1\n"
            " dns-server 8.8.8.8\n"
            "!\n"
            "interface GigabitEthernet0/0\n ip address 10.10.20.1 255.255.255.0\n no shutdown\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="DIST-SW1",
        device_role="l3_switch",
        startup_config_text=(
            "!\nhostname DIST-SW1\n"
            "interface Vlan20\n ip address 10.10.20.2 255.255.255.0\n ip helper-address 10.10.20.1\n no shutdown\n!\n"
            "end\n"
        ),
    )

    phase_b = PhaseBOrchestratorService(db_session)
    await phase_b.reconcile_phase_b(sample_session_id)

    dora = await phase_b.dhcp_engine.simulate_dora(
        sample_session_id,
        DHCPDORARequest(
            client_node="PC-1",
            client_mac="aa:bb:cc:00:11:22",
            ingress_switch_or_router="DIST-SW1",
            ingress_interface="Vlan20",
            vlan_id=20,
        ),
    )
    assert dora.success is True
    # 10.10.20.1 - 10.10.20.10 are excluded, so first lease must be 10.10.20.11
    assert dora.assigned_ip == "10.10.20.11"
    assert dora.default_gateway == "10.10.20.1"
    assert len(dora.dora_trace) == 4
    assert [s.step for s in dora.dora_trace] == ["DISCOVER", "OFFER", "REQUEST", "ACK"]
