from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional
from uuid import UUID

from app.ene.schemas.phase_e_schemas import (
    FaultInjectionRequest,
    InjectedFaultRecord,
    ProgressiveHint,
    ResolutionVerificationResponse,
    RootCauseCorrelationReport,
    ScenarioGenerateRequest,
    StudentEvaluationRequest,
    StudentEvaluationResponse,
    StudentReadinessResponse,
    TroubleshootingScenarioResponse,
)


class FaultEngineInterface(ABC):
    @abstractmethod
    async def inject_faults(self, request: FaultInjectionRequest) -> List[InjectedFaultRecord]:
        ...

    @abstractmethod
    async def detect_faults(self, session_id: UUID) -> RootCauseCorrelationReport:
        ...


class RootCauseEngineInterface(ABC):
    @abstractmethod
    async def correlate_root_cause(self, session_id: UUID) -> RootCauseCorrelationReport:
        ...

    @abstractmethod
    async def suggest_symptoms(self, session_id: UUID) -> List[str]:
        ...


class ScenarioGeneratorInterface(ABC):
    @abstractmethod
    async def generate_scenario(self, request: ScenarioGenerateRequest) -> TroubleshootingScenarioResponse:
        ...

    @abstractmethod
    async def get_progressive_hint(self, scenario_id: UUID, level: int) -> ProgressiveHint:
        ...


class ScoringEngineInterface(ABC):
    @abstractmethod
    async def verify_resolution(
        self, session_id: UUID, scenario_id: Optional[UUID] = None
    ) -> ResolutionVerificationResponse:
        ...

    @abstractmethod
    async def evaluate_student(self, request: StudentEvaluationRequest) -> StudentEvaluationResponse:
        ...


class AnalyticsEngineInterface(ABC):
    @abstractmethod
    async def get_student_readiness(self, student_id: str) -> StudentReadinessResponse:
        ...
