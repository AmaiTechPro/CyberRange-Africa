from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from app.academy.schemas.academy_schemas import (
    DomainCurriculumBundle,
    DomainExamEvaluationResult,
    DomainExamSubmission,
    KnowledgeCheckEvaluationResult,
    KnowledgeCheckSubmission,
    ProgressUpdateRequest,
    StudentDomainProgressRead,
)


class AcademyCurriculumDeliveryInterface(ABC):
    """Delivers structured Domain curriculum trees, lessons, labs, flashcards & cheat sheets."""

    @abstractmethod
    async def get_domain_bundle(self, domain_code: str) -> DomainCurriculumBundle:
        ...


class AcademyAssessmentInterface(ABC):
    """Evaluates Knowledge Checks and Domain Exams with Boson-style rationales."""

    @abstractmethod
    async def evaluate_knowledge_check(
        self, submission: KnowledgeCheckSubmission
    ) -> KnowledgeCheckEvaluationResult:
        ...

    @abstractmethod
    async def evaluate_domain_exam(
        self, submission: DomainExamSubmission
    ) -> DomainExamEvaluationResult:
        ...


class AcademyProgressTrackerInterface(ABC):
    """Tracks per-student completion, XP, and mastery across all curriculum artifacts."""

    @abstractmethod
    async def record_artifact_completion(
        self, request: ProgressUpdateRequest
    ) -> StudentDomainProgressRead:
        ...

    @abstractmethod
    async def get_student_domain_progress(
        self, student_id: str, domain_id: UUID
    ) -> StudentDomainProgressRead:
        ...
