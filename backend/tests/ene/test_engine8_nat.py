from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models, phase_c_models  # noqa: F401
from app.ene.schemas.phase_c_schemas import NATTranslationRequest
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine8_nat_pat_overload_and_static_translation(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="EDGE-R1",
        startup_config_text=(
            "!\nhostname EDGE-R1\n"
            "interface GigabitEthernet0/0\n ip address 10.10.10.1 255.255.255.0\n ip nat inside\n no shutdown\n!\n"
            "interface GigabitEthernet0/1\n ip address 203.0.113.2 255.255.255.252\n ip nat outside\n no shutdown\n!\n"
            "access-list 1 permit 10.10.10.0 0.0.0.255\n"
            "ip nat inside source list 1 interface GigabitEthernet0/1 overload\n"
            "end\n"
        ),
    )
    await phase_a.build_session_topology(session_id=sample_session_id, links=[])
    await PhaseBOrchestratorService(db_session).reconcile_phase_b(sample_session_id)

    phase_c = PhaseCOrchestratorService(db_session)
    await phase_c.reconcile_phase_c(sample_session_id)

    tr = await phase_c.nat_engine.translate_packet(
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
    assert tr.translated is True
    assert tr.nat_type == "PAT_OVERLOAD"
    assert tr.before_nat == "10.10.10.50:5000"
    assert tr.after_nat == "203.0.113.2:1024"
