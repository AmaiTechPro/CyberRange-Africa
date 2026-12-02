from __future__ import annotations

from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.ene.engines.analytics_engine import AnalyticsEngine
from app.ene.engines.fault_catalog import FAULT_CATALOG
from app.ene.engines.fault_engine import FaultEngine
from app.ene.engines.root_cause_engine import RootCauseEngine
from app.ene.engines.scenario_generator import ScenarioGenerator
from app.ene.engines.scoring_engine import ScoringEngine
from app.ene.repositories.phase_e_repositories import TroubleshootingRepository
from app.ene.schemas.phase_e_schemas import (
    FaultInjectionRequest,
    InjectedFaultRecord,
    ProgressiveHint,
    ResolutionVerificationResponse,
    RootCauseCorrelationReport,
    ScenarioGenerateRequest,
    ScenarioMode,
    StudentEvaluationRequest,
    StudentEvaluationResponse,
    StudentReadinessResponse,
    TroubleshootingScenarioResponse,
)

phase_e_router = APIRouter(
    prefix="/ene/troubleshooting",
    tags=["ENE Phase E: Troubleshooting Scenario Engine"],
)


@phase_e_router.get("/catalog")
async def get_fault_catalog(
    current_user=Depends(get_current_user),
) -> List[Dict[str, Any]]:
    return [
        {
            "code": bp.code.value,
            "technology": bp.technology.value,
            "ccna_domain": bp.ccna_domain.value,
            "ccna_objective": bp.ccna_objective,
            "title": bp.title,
            "symptoms": bp.symptoms,
        }
        for bp in FAULT_CATALOG.values()
    ]


@phase_e_router.post("/scenarios/generate", response_model=TroubleshootingScenarioResponse)
async def generate_scenario(
    body: ScenarioGenerateRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    gen = ScenarioGenerator(db)
    try:
        return await gen.generate_scenario(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_e_router.get("/scenarios/{scenario_id}", response_model=TroubleshootingScenarioResponse)
async def get_scenario(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await TroubleshootingRepository(db).get_scenario(scenario_id)
    if not row:
        raise HTTPException(status_code=404, detail="Scenario not found.")
    include_answers = row.mode == ScenarioMode.GUIDED.value or row.status == "RESOLVED"
    return ScenarioGenerator(db)._to_response(row, include_answers=include_answers)


@phase_e_router.get("/scenarios/{scenario_id}/hints/{level}", response_model=ProgressiveHint)
async def get_progressive_hint(
    scenario_id: UUID,
    level: int,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    gen = ScenarioGenerator(db)
    try:
        return await gen.get_progressive_hint(scenario_id, level)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@phase_e_router.post("/inject", response_model=List[InjectedFaultRecord])
async def inject_faults(
    body: FaultInjectionRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    engine = FaultEngine(db)
    try:
        res = await engine.inject_faults(body)
        await db.commit()
        return res
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_e_router.get("/detect/{session_id}", response_model=RootCauseCorrelationReport)
async def detect_faults(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await FaultEngine(db).detect_faults(session_id)


@phase_e_router.get("/symptoms/{session_id}", response_model=List[str])
async def suggest_symptoms(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await RootCauseEngine(db).suggest_symptoms(session_id)


@phase_e_router.post("/verify/{session_id}", response_model=ResolutionVerificationResponse)
async def verify_resolution(
    session_id: UUID,
    scenario_id: Optional[UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    res = await ScoringEngine(db).verify_resolution(session_id, scenario_id=scenario_id)
    await db.commit()
    return res


@phase_e_router.post("/evaluate", response_model=StudentEvaluationResponse)
async def evaluate_student(
    body: StudentEvaluationRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    engine = ScoringEngine(db)
    try:
        return await engine.evaluate_student(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_e_router.get("/readiness/{student_id}", response_model=StudentReadinessResponse)
async def get_student_readiness(
    student_id: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await AnalyticsEngine(db).get_student_readiness(student_id)
