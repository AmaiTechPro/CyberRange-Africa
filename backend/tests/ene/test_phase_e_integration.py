from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.engines.scenario_generator import ScenarioGenerator
from app.ene.models import phase_b_models, phase_c_models, phase_d_models, phase_e_models  # noqa: F401
from app.ene.schemas.phase_e_schemas import (
    FaultCatalogCode,
    ScenarioDifficulty,
    ScenarioGenerateRequest,
    ScenarioMode,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_phase_e_exam_mode_withholds_hints_and_fault_answers(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="EDGE-R1",
        device_role="router",
        startup_config_text=(
            "!\nhostname EDGE-R1\n"
            "interface GigabitEthernet0/0\n ip address 10.10.10.1 255.255.255.0\n ip nat inside\n no shutdown\n!\n"
            "interface GigabitEthernet0/1\n ip address 203.0.113.2 255.255.255.252\n ip nat outside\n no shutdown\n!\n"
            "access-list 10 permit 10.10.10.0 0.0.0.255\n"
            "ip nat inside source list 10 interface GigabitEthernet0/1 overload\n"
            "end\n"
        ),
    )
    await PhaseBOrchestratorService(db_session).reconcile_phase_b(sample_session_id)
    await PhaseCOrchestratorService(db_session).reconcile_phase_c(sample_session_id)

    gen = ScenarioGenerator(db_session)
    exam = await gen.generate_scenario(
        ScenarioGenerateRequest(
            session_id=sample_session_id,
            mode=ScenarioMode.EXAM,
            difficulty=ScenarioDifficulty.BOSON_HARD,
            fault_types=[FaultCatalogCode.NAT_MISSING_INSIDE_INTERFACE],
        )
    )
    # Exam mode withholds progressive hints and fault answers until submission
    assert exam.progressive_hints == []
    assert exam.injected_faults == []
    assert exam.boson_explanation is None

    with pytest.raises(PermissionError):
        await gen.get_progressive_hint(exam.id, 1)
