from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.engines.analytics_engine import AnalyticsEngine
from app.ene.engines.fault_engine import FaultEngine
from app.ene.engines.scenario_generator import ScenarioGenerator
from app.ene.engines.scoring_engine import ScoringEngine
from app.ene.models import phase_b_models, phase_c_models, phase_d_models, phase_e_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_e_schemas import (
    FaultCatalogCode,
    ScenarioDifficulty,
    ScenarioGenerateRequest,
    ScenarioMode,
    StudentEvaluationRequest,
    TroubleshootingTechnology,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine10_guided_scenario_hint_ladder_fix_and_readiness_analytics(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="R1",
        device_role="router",
        startup_config_text=(
            "!\nhostname R1\n"
            "interface GigabitEthernet0/0\n ip address 10.0.12.1 255.255.255.252\n no shutdown\n!\n"
            "router ospf 1\n router-id 1.1.1.1\n network 10.0.12.0 0.0.0.3 area 0\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="R2",
        device_role="router",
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
    await PhaseCOrchestratorService(db_session).reconcile_phase_c(sample_session_id)

    # 1. Generate GUIDED OSPF Area Mismatch scenario on R1
    gen = ScenarioGenerator(db_session)
    scenario = await gen.generate_scenario(
        ScenarioGenerateRequest(
            session_id=sample_session_id,
            mode=ScenarioMode.GUIDED,
            difficulty=ScenarioDifficulty.ASSOCIATE,
            technology=TroubleshootingTechnology.OSPF,
            fault_types=[FaultCatalogCode.OSPF_AREA_MISMATCH],
        )
    )
    assert len(scenario.progressive_hints) == 5

    hint_4 = await gen.get_progressive_hint(scenario.id, 4)
    assert hint_4.level == 4
    assert "show ip ospf" in hint_4.content

    # Root cause correlation detects OSPF_AREA_MISMATCH
    rc = await FaultEngine(db_session).detect_faults(sample_session_id)
    assert rc.primary_fault_type == "OSPF_AREA_MISMATCH"

    # 2. Student applies fix on R1
    await phase_a.apply_cli_commands(
        sample_session_id,
        "R1",
        ["router ospf 1", "no network 0.0.0.0 255.255.255.255 area 51", "network 10.0.12.0 0.0.0.3 area 0"],
    )

    # 3. Evaluate student & verify Boson ExSim review + Readiness Analytics
    eval_res = await ScoringEngine(db_session).evaluate_student(
        StudentEvaluationRequest(
            scenario_id=scenario.id,
            student_id="student-brian",
            resolution_seconds=95.0,
            hints_used=1,
            commands_used=["show ip ospf neighbor", "show ip ospf interface", "network 10.0.12.0 0.0.0.3 area 0"],
            verifications_performed=["show ip ospf neighbor", "show ip route ospf"],
        )
    )
    assert eval_res.passed is True
    assert eval_res.score_pct >= 90.0
    assert eval_res.xp_awarded > 0
    assert "OSPF" in eval_res.boson_review.problem_summary

    readiness = await AnalyticsEngine(db_session).get_student_readiness("student-brian")
    assert readiness.scenarios_completed == 1
    assert readiness.ospf_readiness > 50.0
