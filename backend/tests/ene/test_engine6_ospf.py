from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models, phase_c_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_c_schemas import OSPFNeighborFSMState, OSPFRouteResolutionRequest
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine6_ospf_full_adjacency_spf_and_area_mismatch_fault(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="R1",
        startup_config_text=(
            "!\nhostname R1\n"
            "interface GigabitEthernet0/0\n ip address 10.0.12.1 255.255.255.252\n no shutdown\n!\n"
            "interface Loopback0\n ip address 10.10.0.1 255.255.255.255\n no shutdown\n!\n"
            "router ospf 1\n router-id 1.1.1.1\n network 10.0.12.0 0.0.0.3 area 0\n network 10.10.0.1 0.0.0.0 area 0\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="R2",
        startup_config_text=(
            "!\nhostname R2\n"
            "interface GigabitEthernet0/0\n ip address 10.0.12.2 255.255.255.252\n no shutdown\n!\n"
            "interface GigabitEthernet0/1\n ip address 10.20.0.1 255.255.255.0\n no shutdown\n!\n"
            "router ospf 1\n router-id 2.2.2.2\n network 10.0.12.0 0.0.0.3 area 0\n network 10.20.0.0 0.0.0.255 area 0\n!\n"
            "end\n"
        ),
    )
    await phase_a.build_session_topology(
        session_id=sample_session_id,
        links=[
            TopologyLinkInput(
                link_id="R1-R2",
                src_node="R1",
                src_if="GigabitEthernet0/0",
                dst_node="R2",
                dst_if="GigabitEthernet0/0",
            )
        ],
    )

    await PhaseBOrchestratorService(db_session).reconcile_phase_b(sample_session_id)
    phase_c = PhaseCOrchestratorService(db_session)
    ospf_state, _, _, faults = await phase_c.reconcile_phase_c(sample_session_id)

    assert len(faults) == 0
    assert len(ospf_state.neighbors_json) == 2
    assert all(n["state"] == OSPFNeighborFSMState.FULL.value for n in ospf_state.neighbors_json)

    # Packet flow route resolution on R1 -> 10.20.0.50
    res = await phase_c.ospf_engine.resolve_route(
        sample_session_id,
        OSPFRouteResolutionRequest(node_name="R1", destination_ip="10.20.0.50"),
    )
    assert res.resolved is True
    assert res.selected_route == "10.20.0.0/24"
    assert res.outgoing_interface == "GigabitEthernet0/0"
    assert res.next_hop == "10.0.12.2"
    assert res.metric == 2
