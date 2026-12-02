from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.engines.packet_flow_engine import PacketFlowEngine
from app.ene.models import phase_b_models, phase_c_models, phase_d_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_d_schemas import (
    PacketFinalVerdict,
    PacketTraceRequest,
    SupportedPacketProtocol,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_phase_d_dhcp_trace_and_history_persistence(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="PC-DHCP",
        device_role="endpoint",
        startup_config_text="!\nhostname PC-DHCP\nend\n",
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="R-DHCP",
        device_role="router",
        startup_config_text=(
            "!\nhostname R-DHCP\n"
            "ip dhcp pool LAN_POOL\n network 192.168.10.0 255.255.255.0\n default-router 192.168.10.1\n!\n"
            "interface GigabitEthernet0/0\n ip address 192.168.10.1 255.255.255.0\n no shutdown\n!\n"
            "end\n"
        ),
    )
    await phase_a.build_session_topology(
        session_id=sample_session_id,
        links=[
            TopologyLinkInput(link_id="L1", src_node="PC-DHCP", src_if="eth0", dst_node="R-DHCP", dst_if="GigabitEthernet0/0")
        ],
    )
    await PhaseBOrchestratorService(db_session).reconcile_phase_b(sample_session_id)
    await PhaseCOrchestratorService(db_session).reconcile_phase_c(sample_session_id)

    pfve = PacketFlowEngine(db_session)
    dhcp_trace = await pfve.execute_trace(
        PacketTraceRequest(
            session_id=sample_session_id,
            source_node="PC-DHCP",
            destination_target="R-DHCP",
            protocol=SupportedPacketProtocol.DHCP,
        )
    )
    assert dhcp_trace.verdict == PacketFinalVerdict.DELIVERED
    assert len(dhcp_trace.hops) == 4

    history = await pfve.get_trace_history(sample_session_id)
    assert len(history) == 1
    assert history[0].trace_id == dhcp_trace.trace_id
