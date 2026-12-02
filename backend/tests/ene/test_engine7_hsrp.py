from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models, phase_c_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_c_schemas import HSRPGatewayResolutionRequest
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine7_hsrp_active_standby_election_and_gateway_resolution(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="CORE-SW1",
        device_role="l3_switch",
        startup_config_text=(
            "!\nhostname CORE-SW1\n"
            "spanning-tree vlan 10 priority 4096\n"
            "interface Vlan10\n ip address 10.10.10.2 255.255.255.0\n standby 10 ip 10.10.10.1\n standby 10 priority 150\n standby 10 preempt\n no shutdown\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="CORE-SW2",
        device_role="l3_switch",
        startup_config_text=(
            "!\nhostname CORE-SW2\n"
            "interface Vlan10\n ip address 10.10.10.3 255.255.255.0\n standby 10 ip 10.10.10.1\n standby 10 priority 100\n no shutdown\n!\n"
            "end\n"
        ),
    )
    await phase_a.build_session_topology(session_id=sample_session_id, links=[])
    await PhaseBOrchestratorService(db_session).reconcile_phase_b(sample_session_id)

    phase_c = PhaseCOrchestratorService(db_session)
    _, hsrp_state, _, _ = await phase_c.reconcile_phase_c(sample_session_id)

    grp = hsrp_state.groups_json["grp10:vlan10"]
    assert grp["active_router"] == "CORE-SW1"
    assert grp["standby_router"] == "CORE-SW2"
    assert grp["virtual_mac"] == "0000.0c07.ac0a"

    gw = await phase_c.hsrp_engine.resolve_active_gateway(
        sample_session_id,
        HSRPGatewayResolutionRequest(host_ip="10.10.10.50", gateway_vip="10.10.10.1", vlan_id=10),
    )
    assert gw.resolved is True
    assert gw.resolved_active_gateway == "CORE-SW1"
    assert gw.virtual_mac == "0000.0c07.ac0a"
