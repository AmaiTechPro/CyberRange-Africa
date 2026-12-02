from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.academy.models.academy_models import (
    AcademyBosonExplanation,
    AcademyCheatSheet,
    AcademyDomain,
    AcademyDomainExam,
    AcademyExamQuestion,
    AcademyFlashcard,
    AcademyGuidedLab,
    AcademyInterviewQuestion,
    AcademyKnowledgeCheck,
    AcademyLearningObjective,
    AcademyLesson,
    AcademyLessonSection,
    AcademyTroubleshootingLab,
)
from app.academy.repositories.academy_repository import AcademyRepository
from app.academy.schemas.academy_schemas import (
    BosonExplanationCreate,
    BosonExplanationRead,
    CheatSheetCreate,
    CheatSheetRead,
    DomainCreate,
    DomainCurriculumBundle,
    DomainExamCreate,
    DomainExamDetailRead,
    DomainExamEvaluationResult,
    DomainExamSubmission,
    DomainRead,
    ExamQuestionCreate,
    ExamQuestionRead,
    FlashcardCreate,
    FlashcardRead,
    GuidedLabCreate,
    GuidedLabRead,
    InterviewQuestionCreate,
    InterviewQuestionRead,
    KnowledgeCheckCreate,
    KnowledgeCheckEvaluationResult,
    KnowledgeCheckRead,
    KnowledgeCheckSubmission,
    LearningObjectiveCreate,
    LearningObjectiveRead,
    LessonCreate,
    LessonDetailRead,
    LessonSectionCreate,
    LessonSectionRead,
    ProgressUpdateRequest,
    StudentDomainProgressRead,
    TroubleshootingLabCreate,
    TroubleshootingLabRead,
)
from app.academy.services.academy_service import AcademyService
from app.core.security import get_current_user
from app.db.session import get_db

academy_router = APIRouter(prefix="/academy", tags=["Academy Engine: Curriculum & Mastery"])


# ------------------------------------------------------------------
# Curriculum Structure Authoring Endpoints (Empty Shell Ready for Content)
# ------------------------------------------------------------------

@academy_router.post("/domains", response_model=DomainRead)
async def create_domain(
    body: DomainCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = AcademyRepository(db)
    row = await repo.save(AcademyDomain(**body.model_dump()))
    await db.commit()
    return row


@academy_router.get("/domains/{domain_code}/bundle", response_model=DomainCurriculumBundle)
async def get_domain_curriculum_bundle(
    domain_code: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return await AcademyService(db).get_domain_bundle(domain_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@academy_router.post("/objectives", response_model=LearningObjectiveRead)
async def create_learning_objective(
    body: LearningObjectiveCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["cognitive_level"] = body.cognitive_level.value
    row = await AcademyRepository(db).save(AcademyLearningObjective(**data))
    await db.commit()
    return row


@academy_router.post("/lessons", response_model=LessonDetailRead)
async def create_lesson(
    body: LessonCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = AcademyRepository(db)
    row = await repo.save(AcademyLesson(**body.model_dump()))
    await db.commit()
    detail = await repo.get_lesson_detail(row.id)
    return detail


@academy_router.get("/lessons/{lesson_id}", response_model=LessonDetailRead)
async def get_lesson(
    lesson_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    detail = await AcademyRepository(db).get_lesson_detail(lesson_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return detail


@academy_router.post("/sections", response_model=LessonSectionRead)
async def create_lesson_section(
    body: LessonSectionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["section_type"] = body.section_type.value
    row = await AcademyRepository(db).save(AcademyLessonSection(**data))
    await db.commit()
    return row


@academy_router.post("/boson-explanations", response_model=BosonExplanationRead)
async def create_boson_explanation(
    body: BosonExplanationCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyBosonExplanation(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/knowledge-checks", response_model=KnowledgeCheckRead)
async def create_knowledge_check(
    body: KnowledgeCheckCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["question_type"] = body.question_type.value
    row = await AcademyRepository(db).save(AcademyKnowledgeCheck(**data))
    await db.commit()
    return row


@academy_router.post("/flashcards", response_model=FlashcardRead)
async def create_flashcard(
    body: FlashcardCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyFlashcard(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/guided-labs", response_model=GuidedLabRead)
async def create_guided_lab(
    body: GuidedLabCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyGuidedLab(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/troubleshooting-labs", response_model=TroubleshootingLabRead)
async def create_troubleshooting_lab(
    body: TroubleshootingLabCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyTroubleshootingLab(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/interview-questions", response_model=InterviewQuestionRead)
async def create_interview_question(
    body: InterviewQuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyInterviewQuestion(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/cheat-sheets", response_model=CheatSheetRead)
async def create_cheat_sheet(
    body: CheatSheetCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyCheatSheet(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/exams", response_model=DomainExamDetailRead)
async def create_domain_exam(
    body: DomainExamCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = AcademyRepository(db)
    row = await repo.save(AcademyDomainExam(**body.model_dump()))
    await db.commit()
    return await repo.get_domain_exam(row.id)


@academy_router.post("/exam-questions", response_model=ExamQuestionRead)
async def create_exam_question(
    body: ExamQuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["question_type"] = body.question_type.value
    row = await AcademyRepository(db).save(AcademyExamQuestion(**data))
    await db.commit()
    return row


# ------------------------------------------------------------------
# Assessment Evaluation & Progress Tracking Endpoints
# ------------------------------------------------------------------

@academy_router.post("/knowledge-checks/evaluate", response_model=KnowledgeCheckEvaluationResult)
async def evaluate_knowledge_check(
    body: KnowledgeCheckSubmission,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return await AcademyService(db).evaluate_knowledge_check(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@academy_router.post("/exams/evaluate", response_model=DomainExamEvaluationResult)
async def evaluate_domain_exam(
    body: DomainExamSubmission,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return await AcademyService(db).evaluate_domain_exam(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@academy_router.post("/progress", response_model=StudentDomainProgressRead)
async def update_student_progress(
    body: ProgressUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await AcademyService(db).record_artifact_completion(body)


@academy_router.get("/progress/{student_id}/{domain_id}", response_model=StudentDomainProgressRead)
async def get_student_progress(
    student_id: str,
    domain_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await AcademyService(db).get_student_domain_progress(student_id, domain_id)
