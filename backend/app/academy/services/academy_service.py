
from __future__ import annotations

import time
_BUNDLE_CACHE: dict[str, tuple[float, object]] = {}
_BUNDLE_TTL_SEC = 120.0

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.academy.contracts.academy_interfaces import (
    AcademyAssessmentInterface,
    AcademyCurriculumDeliveryInterface,
    AcademyProgressTrackerInterface,
)
from app.academy.models.academy_models import AcademyLesson
from app.academy.repositories.academy_repository import AcademyRepository
from app.academy.schemas.academy_schemas import (
    BosonExplanationRead,
    CheatSheetRead,
    DomainCurriculumBundle,
    DomainExamDetailRead,
    DomainExamEvaluationResult,
    DomainExamSubmission,
    DomainRead,
    ExamItemReview,
    ExamQuestionRead,
    FlashcardRead,
    GuidedLabRead,
    InterviewQuestionRead,
    KnowledgeCheckEvaluationResult,
    KnowledgeCheckRead,
    KnowledgeCheckSubmission,
    LearningObjectiveRead,
    LessonDetailRead,
    LessonSectionRead,
    ProgressArtifactType,
    ProgressUpdateRequest,
    StudentDomainProgressRead,
    TroubleshootingLabRead,
)


class AcademyService(
    AcademyCurriculumDeliveryInterface,
    AcademyAssessmentInterface,
    AcademyProgressTrackerInterface,
):
    """
    Core Academy Engine orchestrating curriculum bundle delivery, Knowledge Check &
    Domain Exam grading with Boson-style explanations, and per-student Domain mastery.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = AcademyRepository(db)

    async def get_domain_bundle(self, domain_code: str) -> DomainCurriculumBundle:
        key = domain_code.strip().upper()
        cached = _BUNDLE_CACHE.get(key)
        if cached and (time.monotonic() - cached[0]) < _BUNDLE_TTL_SEC:
            return cached[1]
        domain = await self.repo.get_domain_by_code(domain_code)
        if not domain:
            raise ValueError(f"Academy domain '{domain_code}' not found.")

        lessons = await self.repo.list_lessons_with_details(domain.id)
        flashcards = await self.repo.list_flashcards(domain.id)
        guided_labs = await self.repo.list_guided_labs(domain.id)
        ts_labs = await self.repo.list_troubleshooting_labs(domain.id)
        interviews = await self.repo.list_interview_questions(domain.id)
        cheat_sheets = await self.repo.list_cheat_sheets(domain.id)
        exams = await self.repo.list_domain_exams(domain.id)

        bundle = DomainCurriculumBundle(
            domain=DomainRead.model_validate(domain),
            objectives=[LearningObjectiveRead.model_validate(o) for o in domain.objectives],
            lessons=[
                LessonDetailRead(
                    id=ls.id,
                    domain_id=ls.domain_id,
                    objective_id=ls.objective_id,
                    slug=ls.slug,
                    title=ls.title,
                    summary=ls.summary,
                    estimated_minutes=ls.estimated_minutes,
                    display_order=ls.display_order,
                    is_published=ls.is_published,
                    sections=[LessonSectionRead.model_validate(s) for s in ls.sections],
                    knowledge_checks=[KnowledgeCheckRead.model_validate(c) for c in ls.knowledge_checks],
                )
                for ls in lessons
            ],
            flashcards=[FlashcardRead.model_validate(f) for f in flashcards],
            guided_labs=[GuidedLabRead.model_validate(g) for g in guided_labs],
            troubleshooting_labs=[TroubleshootingLabRead.model_validate(t) for t in ts_labs],
            interview_questions=[InterviewQuestionRead.model_validate(i) for i in interviews],
            cheat_sheets=[CheatSheetRead.model_validate(cs) for cs in cheat_sheets],
            exams=[
                DomainExamDetailRead(
                    id=ex.id,
                    domain_id=ex.domain_id,
                    title=ex.title,
                    time_limit_minutes=ex.time_limit_minutes,
                    passing_score_pct=ex.passing_score_pct,
                    question_count=ex.question_count,
                    is_published=ex.is_published,
                    questions=[ExamQuestionRead.model_validate(q) for q in ex.questions],
                )
                for ex in exams
            ],
        )
        _BUNDLE_CACHE[key] = (time.monotonic(), bundle)
        return bundle

    async def evaluate_knowledge_check(
        self, submission: KnowledgeCheckSubmission
    ) -> KnowledgeCheckEvaluationResult:
        kc = await self.repo.get_knowledge_check(submission.check_id)
        if not kc:
            raise ValueError(f"Knowledge check '{submission.check_id}' not found.")

        expected = sorted(a.strip() for a in kc.correct_answers_json)
        actual = sorted(a.strip() for a in submission.selected_answers)
        is_correct = expected == actual and len(expected) > 0

        if is_correct:
            lesson = await self.db.get(AcademyLesson, kc.lesson_id)
            if lesson:
                await self.record_artifact_completion(
                    ProgressUpdateRequest(
                        student_id=submission.student_id,
                        domain_id=lesson.domain_id,
                        artifact_type=ProgressArtifactType.KNOWLEDGE_CHECK,
                        artifact_id=kc.id,
                        xp_delta=15,
                    )
                )

        boson = (
            BosonExplanationRead.model_validate(kc.boson_explanation)
            if kc.boson_explanation
            else None
        )
        await self.db.commit()
        return KnowledgeCheckEvaluationResult(
            check_id=kc.id,
            correct=is_correct,
            correct_answers=kc.correct_answers_json,
            boson_explanation=boson,
        )

    async def evaluate_domain_exam(
        self, submission: DomainExamSubmission
    ) -> DomainExamEvaluationResult:
        exam = await self.repo.get_domain_exam(submission.exam_id)
        if not exam:
            raise ValueError(f"Domain exam '{submission.exam_id}' not found.")

        total_points = sum(q.points for q in exam.questions)
        earned_points = 0.0
        reviews: list[ExamItemReview] = []

        for q in exam.questions:
            selected = submission.answers.get(str(q.id), [])
            is_correct = sorted(a.strip() for a in selected) == sorted(
                a.strip() for a in q.correct_answers_json
            ) and len(q.correct_answers_json) > 0
            if is_correct:
                earned_points += q.points

            reviews.append(
                ExamItemReview(
                    question_id=q.id,
                    correct=is_correct,
                    selected_answers=selected,
                    correct_answers=q.correct_answers_json,
                    boson_explanation=(
                        BosonExplanationRead.model_validate(q.boson_explanation)
                        if q.boson_explanation
                        else None
                    ),
                )
            )

        score_pct = round((earned_points / total_points) * 100.0, 2) if total_points > 0 else 0.0
        passed = score_pct >= exam.passing_score_pct

        prog = await self.repo.get_or_create_progress(submission.student_id, exam.domain_id)
        if score_pct > prog.best_exam_score_pct:
            prog.best_exam_score_pct = score_pct
        if passed:
            prog.exam_passed = True
            prog.total_xp_earned += 250
        await self._recalculate_completion_pct(prog)
        await self.repo.save(prog)
        await self.db.commit()

        return DomainExamEvaluationResult(
            exam_id=exam.id,
            student_id=submission.student_id,
            score_pct=score_pct,
            passing_score_pct=exam.passing_score_pct,
            passed=passed,
            earned_points=earned_points,
            total_points=total_points,
            item_reviews=reviews,
        )

    async def _recalculate_completion_pct(self, prog) -> None:
        lessons = await self.repo.list_lessons_with_details(prog.domain_id)
        flashcards = await self.repo.list_flashcards(prog.domain_id)
        guided_labs = await self.repo.list_guided_labs(prog.domain_id)
        ts_labs = await self.repo.list_troubleshooting_labs(prog.domain_id)

        total_items = len(lessons) + len(flashcards) + len(guided_labs) + len(ts_labs) + 1  # +1 for Domain Exam
        completed_items = (
            len(prog.completed_lesson_ids_json)
            + len(prog.mastered_flashcard_ids_json)
            + len(prog.completed_guided_lab_ids_json)
            + len(prog.completed_ts_lab_ids_json)
            + (1 if prog.exam_passed else 0)
        )
        prog.domain_completion_pct = round(min(100.0, (completed_items / max(total_items, 1)) * 100.0), 2)

    async def record_artifact_completion(
        self, request: ProgressUpdateRequest
    ) -> StudentDomainProgressRead:
        prog = await self.repo.get_or_create_progress(request.student_id, request.domain_id)
        aid = str(request.artifact_id)

        field_map = {
            ProgressArtifactType.LESSON: "completed_lesson_ids_json",
            ProgressArtifactType.SECTION: "completed_section_ids_json",
            ProgressArtifactType.KNOWLEDGE_CHECK: "passed_check_ids_json",
            ProgressArtifactType.FLASHCARD: "mastered_flashcard_ids_json",
            ProgressArtifactType.GUIDED_LAB: "completed_guided_lab_ids_json",
            ProgressArtifactType.TROUBLESHOOTING_LAB: "completed_ts_lab_ids_json",
            ProgressArtifactType.INTERVIEW_QUESTION: "reviewed_interview_ids_json",
        }
        attr = field_map[request.artifact_type]
        current_list = list(getattr(prog, attr) or [])
        if aid not in current_list:
            current_list.append(aid)
            setattr(prog, attr, current_list)
            prog.total_xp_earned += request.xp_delta

        await self._recalculate_completion_pct(prog)
        saved = await self.repo.save(prog)
        await self.db.commit()
        return StudentDomainProgressRead.model_validate(saved)

    async def get_student_domain_progress(
        self, student_id: str, domain_id: UUID
    ) -> StudentDomainProgressRead:
        prog = await self.repo.get_or_create_progress(student_id, domain_id)
        await self.db.commit()
        return StudentDomainProgressRead.model_validate(prog)
